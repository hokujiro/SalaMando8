"""Bucles y decisiones con copias temporales y sin consultar proveedores externos."""
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch
from procesos_test import Run, Scheduler, flow, step, answer, data, manifest
from scheduler import Conflict


def loop(end, to=None, until='yes', maximum=4, **options):
    end['loop']=dict(to=to or end['id'],until=until,max=maximum,**options)
    if until in ('yes','no'):
        end['question']='¿Cumple el objetivo?'
    return end


def respond(run, expected, verdict='sí', summary='dato', failure=None, **extra):
    i,ctx=run.claim()
    assert ctx['paso']==expected,ctx
    run.finish(i,dict(answer(respuesta='privado',resumen=summary,decision=verdict),**extra),failure)
    return ctx


class LoopsTest(unittest.TestCase):
    def test_bad_edges_and_limits(self):
        for d in [flow(loop(step('a',1),'b'),step('b',2)),
                  flow(loop(step('a',1),maximum=100)),
                  flow(loop(step('a',1),maximum=True)),
                  flow(loop(step('a',1),until='tests')),
                  flow(loop(step('a',1),until='invalid')),
                  flow(loop(step('a',1),minutes=-1)),
                  flow(loop(step('a',1),usd='nan')),
                  flow(loop(step('a',1)),loop(step('b',2,('a','always')),'a')),
                  flow(step('a',1),step('b',2),loop(step('c',1,('a','success'),('b','success')),'a'),
                       loop(step('d',2,('a','success'),('b','success')),'b'))]:
            with self.assertRaises(ValueError):
                Run(d)

    def test_parallel_body_and_held_exits(self):
        run=Run(flow(step('initial',1),step('work',2,('initial','success')),
                     step('a',1,('work','success')),step('b',3,('work','success')),
                     loop(step('review',1,('a','success'),('b','success')),'work'),
                     step('final',2,('review','yes')),step('side',2,('work','success'))))
        self.assertEqual(run.budget,7+3*4+4)
        respond(run,'initial')
        for n in (1,2):
            ctx=respond(run,'work')
            self.assertEqual(ctx['loop']['vuelta'],n)
            if n==2:
                self.assertEqual(ctx['loop']['revision'],'faltan pruebas')
                self.assertNotIn('privado',str(ctx))
            a,x=run.claim()
            b,y=run.claim()
            self.assertEqual(set([x['paso'],y['paso']]),{'a','b'})
            run.finish(a,answer(),None)
            self.assertIsNone(run.claim())
            run.finish(b,answer(),None)
            respond(run,'review','no' if n==1 else 'sí','faltan pruebas')
        respond(run,'final')
        respond(run,'side')
        self.assertTrue(run.done and not run.failed)
        self.assertEqual(run.state['loops']['review']['tokens'],40)

    def test_failure_retry_and_cold_context(self):
        run=Run(flow(loop(step('a',1),until='success')))
        respond(run,'a',failure='incidencia')
        ctx=respond(run,'a')
        self.assertEqual(ctx['loop']['error'],'incidencia')
        self.assertTrue(run.done and not run.failed)
        run=Run(flow(loop(step('a',1),until='count',maximum=3,context='none')))
        for _ in range(3):
            ctx=respond(run,'a')
            self.assertFalse(ctx['perfil']['memory'])
            self.assertNotIn('revision',ctx['loop'])
        self.assertTrue(run.done and not run.failed)

    def test_limits_and_failure_output(self):
        for cfg in [dict(tokens=5),dict(usd=.01),dict(usd=.02),dict(minutes=1),dict(stall=2,onStall='fail'),dict(maximum=2)]:
            run=Run(flow(loop(step('a',1),**cfg),step('never',2,('a','yes')),step('fallback',3,('a','failure'))))
            if 'minutes' in cfg:
                run.state['loops']['a']['started']-=61
                self.assertIsNone(run.claim())
            else:
                extra=dict(billing=dict(usd=.01)) if cfg.get('usd')==.01 else {}
                respond(run,'a','no',**extra)
                if 'stall' in cfg or 'maximum' in cfg:
                    respond(run,'a','no')
            self.assertEqual(run.state['steps']['never']['status'],'skipped')
            respond(run,'fallback')
            self.assertTrue(run.done and run.failed)
            self.assertEqual(run.state['loops']['a']['status'],'failure')

    def test_escalate_then_ask(self):
        cfg=flow(loop(step('a',3),stall=1,onStall='escalate',advisors=[2,1],maximum=5))
        cfg['agents']=data()['agents']
        run=Run(cfg)
        respond(run,'a','no')
        for actor in (2,1):
            i,ctx=run.claim()
            self.assertEqual(i,actor)
            self.assertEqual(ctx['fase'],'orientación')
            self.assertNotIn('herramientas',ctx)
            run.finish(i,answer(respuesta='cambia la estrategia'),None)
            self.assertEqual(respond(run,'a','no')['loop']['indicacion'],'cambia la estrategia')
        st=run.state['loops']['a']
        self.assertEqual(st['status'],'waiting')
        self.assertIsNone(run.claim())
        run.flow.loops.resolve(run,dict(step='a',ticket=st['ticket'],decision='repeat',note='prueba alternativa'))
        self.assertEqual(respond(run,'a')['loop']['indicacion'],'prueba alternativa')
        self.assertTrue(run.done and not run.failed)

    def test_human_restart_and_ticket(self):
        cfg=flow(loop(step('a',1),until='human'),step('b',1,('a','success')))
        calls=[]
        def ask(provider,model,prompt,context,stop):
            calls.append(context)
            return answer()
        with tempfile.TemporaryDirectory() as tmp,patch('motor.invoke',ask):
            path=Path(tmp)/'r.db'
            with Scheduler(path) as s:
                s.submit('x',Run(cfg))
                with s.cv:
                    self.assertTrue(s.cv.wait_for(lambda:s.snapshot('x')['loops']['a']['status']=='waiting',timeout=4))
                    ticket=s.snapshot('x')['loops']['a']['ticket']
            with Scheduler(path) as s:
                reply=dict(step='a',decision='repeat',ticket=ticket,note='segunda vuelta')
                s.control('x','/loop',reply)
                with s.cv:
                    self.assertTrue(s.cv.wait_for(lambda:s.snapshot('x')['loops']['a']['status']=='waiting',timeout=4))
                    with self.assertRaises(Conflict):
                        s.control('x','/loop',reply)
                    s.control('x','/loop',dict(reply,ticket=s.snapshot('x')['loops']['a']['ticket'],decision='accept'))
                    self.assertTrue(s.cv.wait_for(lambda:s.snapshot('x')['done'],timeout=4))
                self.assertEqual([x['paso'] for x in calls],['a','a','b'])
                self.assertEqual(calls[1]['loop']['indicacion'],'segunda vuelta')

    def test_recover_mid_iteration(self):
        cfg=flow(step('a',1),loop(step('b',2,('a','success')),'a'))
        calls=[]
        started=threading.Event()
        def ask(provider,model,prompt,context,stop):
            n=context['loop']['vuelta']
            calls.append((context['paso'],n))
            if calls[-1]==('b',2) and not started.is_set():
                started.set()
                stop.wait(4)
                raise RuntimeError()
            return answer(respuesta='trabajo',resumen='dato',decision='sí' if n==2 else 'no')
        with tempfile.TemporaryDirectory() as tmp,patch('motor.invoke',ask):
            path=Path(tmp)/'r.db'
            with Scheduler(path) as s:
                s.submit('x',Run(cfg))
                self.assertTrue(started.wait(4))
            with Scheduler(path) as s:
                with s.cv:
                    self.assertTrue(s.cv.wait_for(lambda:s.snapshot('x')['done'],timeout=4))
                self.assertFalse(s.snapshot('x')['failed'])
                self.assertEqual(calls,[('a',1),('b',1),('a',2),('b',2),('b',2)])

    def test_simultaneous_loops_and_stop(self):
        run=Run(flow(loop(step('first',1),until='human'),loop(step('second',2),until='count',maximum=2),
                     step('join',3,('first','success'),('second','success'))))
        i,_=run.claim()
        j,_=run.claim()
        run.finish(i,answer(),None)
        run.finish(j,answer(),None)
        respond(run,'second')
        self.assertIsNone(run.claim())
        self.assertFalse(run.done)
        self.assertEqual(run.state['loops']['first']['iteration'],1)
        self.assertEqual(run.state['loops']['second']['iteration'],2)
        run.cancel()
        self.assertTrue(run.done)
        self.assertEqual(run.state['loops']['first']['status'],'stopped')

    def test_reject_blocks_side_output(self):
        run=Run(flow(step('draft',1),loop(step('review',2,('draft','success')),'draft','human'),
                     step('publish',3,('draft','success'))))
        respond(run,'draft')
        respond(run,'review')
        st=run.state['loops']['review']
        self.assertIsNone(run.claim())
        run.flow.loops.resolve(run,dict(step='review',ticket=st['ticket'],decision='reject'))
        self.assertTrue(run.done and run.failed)
        self.assertEqual(run.state['steps']['publish']['status'],'skipped')

    def test_automatic_workspace_verification(self):
        def ask(provider,model,prompt,context,stop):
            if context['resultados']:
                return answer()
            return answer(herramienta=dict(tipo='escribir',ruta='dato.txt',contenido=str(context['loop']['vuelta'])))
        with tempfile.TemporaryDirectory() as tmp,patch('motor.invoke',ask):
            root=Path(tmp)/'source'
            root.mkdir()
            (root/'dato.txt').write_text('0')
            with Scheduler(Path(tmp)/'r.db') as s:
                w=s.configure(dict(project='demo',root=str(root),grants={'1':['read','write','test']},
                                   commands=[],tests=['grep 2 dato.txt','ls dato.txt']))
                cfg=flow(loop(step('a',1),until='tests'))
                cfg.update(workspace=manifest(w,[1]),toolLimit=8,projectKey='demo')
                run=Run(cfg)
                s.submit('a'*36,run)
                with s.cv:
                    self.assertTrue(s.cv.wait_for(lambda:run.done,timeout=10),run.events)
                self.assertFalse(run.failed,run.events)
                self.assertEqual([e['ok'] for e in run.events if e.get('action')=='prueba'],[False,True,True,True])
                self.assertEqual((root/'dato.txt').read_text(),'0')
                self.assertEqual(run.state['calls'],4)


if __name__=='__main__':
    unittest.main()
