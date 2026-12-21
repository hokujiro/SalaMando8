"""Flujos, reanudación e intercambios sin modelos reales."""
import json
import sys
import tempfile
import threading
import unittest
import uuid
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from motor import Run
from scheduler import Scheduler
from motor_test import data
from workspaces import manifest


def step(key, actor, *deps, join='all', question=''):
    return dict(id=key, title=key, task='Haz '+key, agent=actor, join=join, question=question,
                deps=[{'from':src,'when':condition} for src,condition in deps])


def flow(*steps):
    d=data()
    d.update(workflow=dict(name='Flujo', steps=list(steps)), roots=[steps[0]['agent']])
    d['agents']=[a for a in d['agents'] if a['id'] in [s['agent'] for s in steps]]
    return d


def answer(**obj):
    return dict(answer=json.dumps(obj or dict(respuesta='privado',resumen='dato')),usage={'total':5})


class Processes(unittest.TestCase):
    def test_graph_validation(self):
        for config in [
            flow(step('a',1,('b','always')),step('b',2,('a','failure'))),
            flow(step('a',1,('a','success'))),flow(step('a',1,('missing','always'))),
            flow(step('a',1),step('a',2)),flow(step('a',1),step('b',2,('a','yes'))),
            flow(step('a',1),step('b',2,('a','success'),('a','failure'))),
            flow(step('a',1),step('b',2,('a','other'))),
            flow(step('a',1,join='anything')),flow(step('a',1),step('b',5)),
            flow(*(step(str(i),1) for i in range(33))),
            dict(flow(step('a',1)),shareDeliveries=True),
            dict(flow(step('a',1)),chatLimit=1),dict(data(),chatLimit=7),
            dict(data(),guests=[1],chatLimit=1),
            dict(data(),guests=[3],chatLimit=2,workspace={'grants':{'3':['read']}})]:
            with self.assertRaises(ValueError):
                Run(config)

    def test_parallel_branches_and_memory(self):
        run=Run(flow(step('a',1,question='¿Bien?'),step('b',2),
                     step('c',3,('a','yes')),step('d',3,('a','no')),
                     step('e',2,('c','always')),step('f',1,('c','success'),('d','success'),('b','success'),join='any'),
                     step('g',1,('c','success'),('d','always'))))
        a,x=run.claim()
        b,y=run.claim()
        self.assertEqual((a,b),(1,2))
        self.assertIsNone(run.claim())
        run.finish(a,answer(respuesta='privado',resumen='elige',decision='no'),None)
        c,z=run.claim()
        self.assertEqual(z['paso'],'d')
        self.assertEqual(z['informes'][0]['decision'],'no')
        run.finish(c,answer(),None)
        self.assertIsNone(run.claim())
        run.finish(b,answer(),None)
        i,ctx=run.claim()
        self.assertEqual(ctx['paso'],'f')
        self.assertEqual([x['paso'] for x in ctx['informes']],['d','b'])
        self.assertNotIn('privado',str(ctx))
        self.assertEqual(ctx['perfil']['memory'],'elige')
        run.finish(i,answer(),None)
        self.assertTrue(run.done)
        self.assertFalse(run.failed)
        self.assertEqual([k for k,s in run.state['steps'].items() if s['status']=='skipped'],['c','e','g'])
        self.assertEqual(run.state['calls'],4)

    def test_decision_and_failure(self):
        for flag,expected in [('sí','good'),('otra','bad')]:
            run=Run(flow(step('a',1,question='ok'),step('good',2,('a','yes')),
                         step('bad',2,('a','failure')),step('both',2,('a','always'))))
            i,ctx=run.claim()
            run.finish(i,answer(respuesta='privado',resumen='claro',decision=flag),None)
            j,y=run.claim()
            self.assertEqual(y['paso'],expected)
            self.assertIsNone(run.claim())
            run.finish(j,answer(),None)
            k,z=run.claim()
            self.assertEqual(z['paso'],'both')
            run.finish(k,answer(),None)
            self.assertTrue(run.done)
            self.assertEqual(run.failed,expected=='bad')

    def test_guests_and_unauthorized_requests(self):
        d=dict(data(),chatLimit=1,guests=[2,3])
        run=Run(d)
        i,ctx=run.claim()
        self.assertFalse(ctx['subordinados'])
        run.finish(i,answer(consultar=dict(id=2,mensaje='prueba')),None)
        j,msg=run.claim()
        self.assertNotIn('memory',msg['perfil'])
        self.assertNotIn('herramientas',msg)
        self.assertNotIn('objetivo',msg)
        run.finish(j,answer(respuesta='vale',delegar=[dict(id=3,tarea='trabajo')]),None)
        k,ctx=run.claim()
        self.assertEqual(ctx['conversaciones'][-1]['mensaje'],'vale')
        self.assertFalse(ctx['colegas'])
        run.finish(k,answer(respuesta='fin',resumen='ok',delegar=[dict(id=2,tarea='trabajo')]),None)
        self.assertTrue(run.done)
        self.assertEqual([e['agent'] for e in run.events if e['kind']=='usage'],[1,2,1])
        for bad,target in [(d,1),(d,99),(data(),2)]:
            run=Run(bad)
            i,_=run.claim()
            run.finish(i,answer(consultar=dict(id=target,mensaje='prueba')),None)
            self.assertTrue(run.failed)
            self.assertFalse(any(e['kind']=='dialogue' for e in run.events))

    def test_peer_serialization_and_cancellation(self):
        d=dict(flow(step('a',1),step('b',2),step('c',3)),chatLimit=3)
        run=Run(d)
        for i in range(3):run.claim()
        for i in (1,2):
            run.finish(i,answer(consultar={'id':3,'mensaje':'duda'}),None)
            self.assertIsNone(run.claim())
        run.finish(3,answer(),None)
        k,x=run.claim()
        self.assertEqual(x['agente'],3)
        self.assertIsNone(run.claim())
        run.pause(True)
        run.finish(k,answer(respuesta='primera'),None)
        self.assertIsNone(run.claim())
        run.pause(False)
        m,y=run.claim()
        self.assertEqual(y['agente'],3)
        self.assertNotIn('primera',str(y))
        run.cancel()
        self.assertEqual(run.state['steps']['b']['status'],'stopped')
        self.assertTrue(run.done)

    def test_budget_and_invalid_reply(self):
        for budget in (1,5):
            run=Run(dict(flow(step('a',1),step('b',2,('a','success'))),budget=budget,chatLimit=1))
            i,_=run.claim()
            run.finish(i,answer(consultar={'id':2,'mensaje':'duda'}),None)
            if budget==5:
                j,_=run.claim()
                run.finish(j,answer(herramienta={'tipo':'leer','ruta':'x'}),None)
            self.assertTrue(run.done and run.failed)
            self.assertEqual(run.state['steps']['b']['status'],'skipped')
            self.assertFalse(any(e['kind']=='tool_request' for e in run.events))

    def test_chat_limit_shared_by_parallel_steps(self):
        run=Run(dict(flow(step('a',1),step('b',2),step('c',3)),chatLimit=1))
        i,x=run.claim()
        j,y=run.claim()
        self.assertEqual(x['consultas_disponibles'],1)
        self.assertEqual(y['consultas_disponibles'],0)
        run.finish(i,answer(),None)
        k,z=run.claim()
        self.assertEqual(z['consultas_disponibles'],1)
        run.finish(k,answer(consultar=dict(id=1,mensaje='Duda')),None)
        run.finish(j,answer(),None)
        peer,ctx=run.claim()
        self.assertEqual(ctx['agente'],1)
        run.finish(peer,answer(),None)
        k,z=run.claim()
        self.assertEqual(z['consultas_disponibles'],0)
        run.finish(k,answer(),None)
        self.assertEqual(run.state['calls'],5)
        self.assertTrue(run.done)

    def test_workspace_limit_across_steps_and_guest_exclusion(self):
        calls=[]
        def ask(provider, model, prompt, context, stop):
            calls.append(context)
            if len(calls)==1:
                return answer(herramienta={'tipo':'leer','ruta':'informe.txt'})
            if len(calls)==2:
                return answer(consultar={'id':2,'mensaje':'¿Opinión?'})
            return answer()
        with tempfile.TemporaryDirectory() as tmp,patch('motor.invoke',ask):
            root=Path(tmp)/'proyecto'
            root.mkdir()
            (root/'informe.txt').write_text('texto privado')
            with Scheduler(Path(tmp)/'test.db') as s:
                config=s.configure(dict(project='demo',root=str(root),grants={'1':['read'],'2':['read']},
                                        commands=[],tests=[]))
                d=flow(step('a',1),step('b',1,('a','success')))
                d['agents'].append(data()['agents'][1])
                d.update(guests=[2],chatLimit=1,toolLimit=1,projectKey='demo',workspace=manifest(config,[1]))
                run=Run(d)
                s.submit(str(uuid.uuid4()),run)
                with s.cv:
                    self.assertTrue(s.cv.wait_for(lambda:run.done,timeout=5))
                self.assertFalse(run.failed,run.events)
                self.assertIn('texto privado',str(calls[1]))
                self.assertEqual(calls[2]['fase'],'consulta')
                self.assertNotIn('texto privado',str(calls[2]))
                self.assertNotIn('herramientas',calls[2])
                self.assertIn('texto privado',str(calls[3]))
                self.assertEqual(calls[-1]['paso'],'b')
                self.assertEqual(calls[-1]['herramientas'],[])
                self.assertNotIn('texto privado',str(calls[-1]))
                self.assertEqual(calls[-1]['conversaciones'],[])

    def test_restart_during_peer_reply(self):
        cfg=dict(flow(step('begin',1),step('next',2,('begin','success'))),chatLimit=1)
        started=threading.Event()
        calls=[]
        def ask(provider, model, prompt, context, stop):
            name=context['fase']
            calls.append((name,provider))
            if name=='consulta':
                if not started.is_set():
                    started.set()
                    stop.wait(5)
                    raise RuntimeError('interrumpido')
                return answer(respuesta='respuesta recuperada')
            if context['paso']=='next':
                if not context['conversaciones']:
                    return answer(consultar=dict(id=1,mensaje='¿Dato?'))
                return answer(respuesta='entrega',resumen=context['conversaciones'][-1]['mensaje'])
            return answer()
        with tempfile.TemporaryDirectory() as tmp,patch('motor.invoke',ask):
            path=Path(tmp)/'run.db'
            with Scheduler(path) as s:
                s.submit('x',Run(cfg))
                self.assertTrue(started.wait(5))
            with Scheduler(path) as s:
                with s.cv:
                    self.assertTrue(s.cv.wait_for(lambda:'x' not in s.active,timeout=5))
                state=s.snapshot('x')
                self.assertFalse(state['failed'])
                self.assertEqual(state['recoveries'],1)
                self.assertEqual(state['events'][-1]['summary'],'respuesta recuperada')
                self.assertEqual([e['body'] for e in state['events'] if e['kind']=='dialogue'],['¿Dato?','respuesta recuperada'])
                self.assertEqual(calls,[('paso','gemini'),('paso','codex'),('consulta','gemini'),('consulta','gemini'),('paso','codex')])


if __name__=='__main__':
    unittest.main()
