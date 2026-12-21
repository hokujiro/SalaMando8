"""Retornos explícitos sobre tramos del flujo. Todo el estado mutable vive en el checkpoint."""
import hashlib
import json
import time

from consumo import money, natural, quote


def check(ok):
    if not ok:
        raise ValueError('Configuración de loop no válida')


def whole(value, low, high):
    check(type(value) is int and low <= value <= high)
    return value


class Loops:
    def __init__(self, flow):
        self.steps = flow.steps
        self.rules, self.owner, self.segments = {}, {}, {}
        self.advisors = set()
        self.maximum = len(flow.steps)
        ancestors = {}
        for key in flow.order:
            ancestors[key] = {key}
            for dep in flow.steps[key]['deps']:
                ancestors[key].update(ancestors[dep['from']])
        for end in flow.order:
            step = flow.steps[end]
            if 'loop' not in step:
                continue
            raw = step['loop']
            check(type(raw) is dict and type(raw.get('to')) is str and raw['to'] in ancestors[end])
            cfg = dict(stall=0, minutes=0, tokens=0, usd=0, context='summary', onStall='ask', advisors=[])
            cfg.update(raw)
            until = cfg.get('until')
            check(until in ('yes','no','success','count','human','tests'))
            if until in ('yes','no'):
                check(step.get('question','').strip())
            whole(cfg.get('max'), 2, 32)
            whole(cfg['stall'], 0, 32)
            whole(cfg['minutes'], 0, 10080)
            natural(cfg['tokens'])
            cfg['amount'] = money(cfg['usd'])
            check(not cfg['usd'] or cfg['amount'])
            check(cfg['context'] in ('summary','errors','none'))
            check(cfg['onStall'] in ('ask','fail','escalate'))
            advisors = cfg['advisors']
            check(type(advisors) is list and len(advisors)<=2 and all(type(i) is int for i in advisors))
            check(len(set(advisors))==len(advisors) and (not advisors or cfg['onStall']=='escalate'))
            self.advisors.update(advisors)
            members = [k for k in flow.order if k in ancestors[end] and cfg['to'] in ancestors[k]]
            for k in members:
                check(k not in self.owner)
                self.owner[k] = end
            self.rules[end], self.segments[end] = cfg, members
            self.maximum += (cfg['max']-1)*len(members) + len(advisors)
        # Al retener todas las salidas hasta cerrar cada tramo, el grafo contraído también ha de ser acíclico.
        groups = {}
        for key, step in self.steps.items():
            dest = self.owner.get(key,key)
            parents = groups.setdefault(dest,set())
            for dep in step['deps']:
                src = self.owner.get(dep['from'],dep['from'])
                if src != dest:
                    parents.add(src)
        while groups:
            ready = {k for k,parents in groups.items() if not parents.intersection(groups)}
            check(ready)
            for k in ready:
                groups.pop(k)

    def validate_tools(self, run):
        for end,cfg in self.rules.items():
            if cfg['until']=='tests':
                w = run.data.get('workspace') or {}
                check('test' in run.grants.get(str(self.steps[end]['agent']),[]))
                check(0 < len(w.get('tests',[])) <= run.tool_limit)

    def start(self, run):
        if self.rules:
            run.state['loops'] = {end:dict(status='pending',iteration=1,streak=0,tokens=0,amount=0,
                                           escalations=0) for end in self.rules}

    def decorate(self, run, kind, i, payload):
        end = self.owner.get(payload.get('step'))
        if not end:
            return
        state = run.state['loops'][end]
        payload.update(loop=end, iteration=state['iteration'])
        if kind!='usage':
            return
        actor = run.members[i]
        total, _, _, _, amount, _ = quote(actor['provider'], actor['model'], payload.get('usage'),
                                           payload.get('billing'), run.rates)
        state['tokens'] += total or 0
        state['amount'] += amount or 0
        if total is None:
            state['unknown'] = True
        if amount is None:
            state['unpriced'] = True

    def limit(self, run, end, operation=False):
        cfg, state = self.rules[end], run.state['loops'][end]
        if cfg['minutes'] and time.time() >= state.get('started',time.time()) + 60*cfg['minutes']:
            return 'Tiempo máximo del loop alcanzado.'
        if cfg['tokens'] and (state.get('unknown') or state['tokens']>=cfg['tokens']):
            return 'Faltan datos de tokens.' if state.get('unknown') else 'Límite de tokens del loop alcanzado.'
        if cfg['amount'] and (state.get('unpriced') or state['amount']>=cfg['amount']):
            return 'Coste del loop desconocido.' if state.get('unpriced') else 'Presupuesto del loop agotado.'
        if not operation and run.state['calls']>=run.budget:
            return 'Límite de consultas alcanzado.'
        return state.get('blocked')

    def visible(self, run, key, source):
        end = self.owner.get(source)
        return not end or end==self.owner.get(key) or run.state['loops'][end]['status'] in ('success','failure','skipped')

    def record(self, run, end, body):
        return run.emit('loop',self.steps[end]['agent'],step=end,body=body)

    def close(self, run, end, status, reason):
        state = run.state['loops'][end]
        state.update(status=status, reason=reason)
        if status!='success':
            # Una salida lateral nunca publica resultados de una vuelta rechazada.
            for k in self.segments[end]:
                if k!=end and run.state['steps'][k]['status']=='success':
                    run.state['steps'][k] = dict(status='skipped')
        if status=='failure':
            run.state['failed'] = True
            result = run.emit('error',self.steps[end]['agent'],step=end,to=0,body=reason)
            run.state['steps'][end].update(status='failure',decision='',result=result)
        else:
            self.record(run,end,reason)

    def repeat(self, run, end, note=''):
        state = run.state['loops'][end]
        state.update(iteration=state['iteration']+1,status='running',note=note,reason='')
        for k in self.segments[end]:
            run.state['steps'][k] = dict(status='pending')
        self.record(run,end,'Nueva vuelta. '+note if note else 'Comienza otra vuelta.')

    def ask(self, run, end, reason):
        state = run.state['loops'][end]
        state.update(status='waiting',reason=reason,ticket=self.record(run,end,reason))

    def resolve(self, run, data):
        end = data.get('step')
        check(type(end) is str and end in self.rules)
        state, cfg = run.state['loops'][end], self.rules[end]
        check(state['status']=='waiting' and state['ticket']==data.get('ticket'))
        action, note = data.get('decision'), data.get('note','')
        check(type(note) is str and len(note)<=1000 and action in ('accept','repeat','reject'))
        if action=='accept':
            check(cfg['until']=='human' and state['valid'])
            self.close(run,end,'success','Entrega aprobada por Dirección.')
        elif action=='reject':
            self.close(run,end,'failure','Dirección rechazó la entrega. '+note)
        else:
            check(state['iteration'] < cfg['max'])
            reason = self.limit(run,end)
            if reason:
                self.close(run,end,'failure',reason)
            else:
                state['streak'] = 0
                self.repeat(run,end,note.strip())
        run.flow.advance(run)

    def evaluate(self, run, end):
        cfg, state = self.rules[end], run.state['loops'][end]
        steps = run.state['steps']
        current = [steps[k] for k in self.segments[end]]
        if not all(s['status'] in ('success','failure','skipped') for s in current):
            return False
        tail = steps[end]
        errors = [s for s in current if s['status']=='failure']
        if tail['status']=='skipped' and not errors:
            self.close(run,end,'skipped','No se activó el cierre del loop.')
            return True
        until, n = cfg['until'], state['iteration']
        valid = not errors and tail['status']=='success'
        state.update(valid=valid,previous=(errors or [tail])[-1]['result'])
        event = run.events[state['previous']]
        signature = [event.get('decision'),event.get('summary',event['body'])]
        # En verificaciones importa qué pruebas fallan, aunque el modelo reformule su explicación.
        tests = [(e['recipe'],e['ok']) for e in run.events if e.get('loop')==end
                 and e['iteration']==n and e['kind']=='tool' and e['action']=='prueba']
        if tests and not all(dict(tests).values()):
            signature = sorted(dict(tests).items())
        digest = hashlib.sha256(json.dumps(signature,sort_keys=True).lower().encode()).hexdigest()
        state.update(streak=state['streak']+1 if state.get('digest')==digest else 1,digest=digest)
        if valid and (until in ('success','tests') or until==tail.get('decision') or
                      (until=='count' and n==cfg['max'])):
            self.close(run,end,'success','Objetivo del loop cumplido.')
        elif until=='human' and valid:
            self.ask(run,end,'Revisa la entrega y decide si la apruebas.')
        elif n>=cfg['max']:
            self.close(run,end,'failure','Máximo de vueltas alcanzado sin cumplir la condición.')
        elif self.limit(run,end):
            self.close(run,end,'failure',self.limit(run,end))
        elif cfg['stall'] and state['streak']>=cfg['stall'] and until not in ('count','human'):
            reason = 'Sin progreso durante %d vueltas.' % state['streak']
            if cfg['onStall']=='fail':
                self.close(run,end,'failure',reason)
            elif state['escalations']<len(cfg['advisors']):
                state.update(status='advice',reason=reason)
                self.record(run,end,reason+' Se solicita orientación.')
            else:
                self.ask(run,end,reason+' Se necesita tu indicación.')
        else:
            self.repeat(run,end)
        return True

    def settle(self, run):
        changed = False
        for end,cfg in self.rules.items():
            state = run.state['loops'][end]
            if state['status']=='advice':
                i = cfg['advisors'][state['escalations']]
                prev = run.nodes.get(i,{})
                if prev and prev['status']!='done':
                    continue
                state.update(status='advising',escalations=state['escalations']+1)
                task = 'Propón un cambio concreto para desbloquear '+self.steps[end]['title']
                run.nodes[i] = dict(step=end,phase='orientación',status='ready',task=task,
                                    children=[],round=0,used=prev.get('used',0))
                run.emit('task',i,step=end,to=0,body=task)
                changed = True
            elif state['status'] in ('pending','running'):
                changed |= self.evaluate(run,end)
        return changed

    def advised(self, run, i, text):
        node = run.nodes[i]
        node.update(status='done')
        end = node['step']
        state = run.state['loops'][end]
        if text:
            run.emit('advice',i,body=text)
            state.update(streak=0)
            self.repeat(run,end,text)
        elif self.limit(run,end):
            self.close(run,end,'failure',self.limit(run,end))
        elif state['escalations']<len(self.rules[end]['advisors']):
            state['status']='advice'
        else:
            self.ask(run,end,'No se obtuvo una orientación. ¿Cómo debe continuar el equipo?')
        run.flow.advance(run)

    def context(self, run, key, data, advice=False):
        end = self.owner.get(key)
        if not end:
            return
        cfg, state = self.rules[end], run.state['loops'][end]
        info = dict(vuelta=state['iteration'],maximo=cfg['max'],hasta=cfg['until'],cierre=key==end)
        data['loop'] = info
        if advice:
            info['motivo'] = state['reason']
        if 'previous' not in state:
            return
        if state.get('note'):
            info['indicacion'] = state['note']
        event = run.events[state['previous']]
        if advice or cfg['context']!='none':
            if event['kind']=='error':
                info['error'] = event['body']
                if not advice and cfg['until']=='tests' and self.steps[key]['agent']==self.steps[end]['agent']:
                    # El detalle de la salida de una prueba solo vuelve al propietario de la copia.
                    failed = [e for e in run.events if e.get('step')==end and e.get('iteration')==event['iteration']
                              and e['kind']=='tool' and e['action']=='prueba' and not e['ok']]
                    if failed:
                        info['fallos_pruebas'] = [dict(prueba=e['recipe'],salida=e.get('output','')[:1000])
                                                  for e in failed[-3:]]
            elif advice or cfg['context']=='summary' or event.get('decision'):
                info['revision'] = event['summary']
            if event.get('decision'):
                info['decision'] = event['decision']
