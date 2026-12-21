"""Plan de ejecución inmutable. El estado mutable y los eventos se guardan con el encargo."""
import re
import time
from bucles import Loops

CONDITIONS = ('success', 'failure', 'always', 'yes', 'no')
TERMINAL = ('success', 'failure', 'skipped')


def require(test):
    if not test:
        raise ValueError('Flujo no válido')


def valid_text(value, size):
    return type(value) is str and value.strip() and len(value) <= size


class Workflow:
    def __init__(self, spec, team, root):
        require(type(spec) is dict and valid_text(spec.get('name'), 90))
        self.name = spec['name']
        steps = spec.get('steps')
        require(type(steps) is list and 1 <= len(steps) <= 32)
        self.steps = {}
        self.actors = set()
        for step in steps:
            require(type(step) is dict)
            key, actor = step.get('id'), step.get('agent')
            require(type(key) is str and re.fullmatch('[a-zA-Z0-9-]{1,50}', key) and key not in self.steps)
            require(type(actor) is int and actor in team)
            require(valid_text(step.get('title'), 90) and valid_text(step.get('task'), 3000))
            require(step.get('join') in ('all','any') and type(step.get('deps')) is list)
            require(type(step.get('question','')) is str and len(step.get('question','')) <= 500)
            require(type(step.get('recall',True)) is bool)
            self.steps[key] = step
            self.actors.add(actor)
        require(steps[0]['agent'] == root)
        # La lista del editor se puede reordenar libremente. Validar todas las aristas antes de arrancar.
        self.order = []
        visiting = set()
        def visit(key):
            require(key not in visiting)
            if key in self.order:
                return
            visiting.add(key)
            parents = set()
            for dep in self.steps[key]['deps']:
                require(type(dep) is dict and dep.get('when') in CONDITIONS)
                source = dep.get('from')
                require(type(source) is str and source in self.steps and source not in parents)
                if dep['when'] in ('yes','no'):
                    require(valid_text(self.steps[source].get('question'), 500))
                parents.add(source)
                visit(source)
            visiting.remove(key)
            self.order.append(key)
        for key in self.steps:
            visit(key)
        self.loops = Loops(self)
        require(self.actors | self.loops.advisors == team)

    def start(self, run):
        self.loops.start(run)
        run.state['steps'] = {key:dict(status='pending') for key in self.steps}
        self.advance(run)

    def finish(self, run, i, result):
        key = run.nodes[i]['step']
        event = run.events[result]
        run.state['steps'][key].update(status='failure' if event['kind']=='error' else 'success',
                                       decision=event.get('decision',''), result=result)
        self.advance(run)

    @staticmethod
    def matches(state, when):
        if state['status']=='skipped':
            return False
        return when in ('always', state['status'], state.get('decision'))

    def advance(self, run):
        while True:
            self.queue(run)
            if not self.loops.settle(run):
                break
        if (all(s['status'] in TERMINAL for s in run.state['steps'].values()) and
                all(s['status'] in TERMINAL for s in run.state.get('loops',{}).values())):
            run.state.update(done=True, paused=False)

    def queue(self, run):
        states = run.state['steps']
        for key in self.order:
            state, step = states[key], self.steps[key]
            if state['status'] != 'pending':
                continue
            deps = step['deps']
            if any(states[d['from']]['status'] not in TERMINAL or
                   not self.loops.visible(run,key,d['from']) for d in deps):
                continue
            inputs = [d['from'] for d in deps if self.matches(states[d['from']], d['when'])]
            i = step['agent']
            if deps and (not inputs or (step['join']=='all' and len(inputs)!=len(deps))):
                state.update(status='skipped')
                run.emit('skipped', i, step=key, body=step['title']+' · No se cumplieron las condiciones.')
                continue
            previous = run.nodes.get(i, {})
            if previous and previous['status'] != 'done':
                continue
            # Una sola tarea activa por agente, incluso si hay dos ramas independientes.
            if key in self.loops.owner:
                loop = run.state['loops'][self.loops.owner[key]]
                loop.setdefault('started',time.time())
                loop.update(status='running')
                state['iteration'] = loop['iteration']
            state.update(status='queued', inputs=inputs)
            run.nodes[i] = dict(step=key, phase='paso', status='ready', task=step['task'],
                                children=[], round=0, used=previous.get('used',0))
            run.emit('task', i, step=key, to=0, body=step['title']+' · '+step['task'])

    def context(self, run, i, data):
        key = run.nodes[i]['step']
        step = self.steps[key]
        states = run.state['steps']
        data.update(flujo=self.name, objetivo_general=run.data['task'], paso=step['title'],
                    pregunta=step.get('question','').strip())
        self.loops.context(run,key,data)
        # Solo resúmenes de las entradas que se activaron. Nunca el texto privado de una respuesta inválida.
        for source in states[key]['inputs']:
            state = states[source]
            event = run.events[state['result']]
            info = dict(paso=self.steps[source]['title'], agente=run.members[event['agent']]['name'],
                        estado=state['status'], decision=state['decision'])
            if event['kind']=='report':
                info['resumen'] = event['summary']
            else:
                info['error'] = event['body']
            data['informes'].append(info)
        end = self.loops.owner.get(key)
        if end and self.loops.rules[end]['context']!='summary':
            return
        for event in reversed(run.events):
            if event['agent']==i and event['kind']=='report':
                data['perfil']['memory'] = event['summary']
                break
