"""Trabajo real del planificador con proveedores simulados, sin red ni credenciales."""
import json
from pathlib import Path
import sys
import subprocess
import tempfile
import threading
import time
import unittest
from unittest.mock import patch

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import motor
from scheduler import Scheduler, Conflict


def team(bosses=(0,1,1), **options):
    data = dict(project="Demo", projectKey="demo", idea="", task="Escribe", meeting=False,
                roots=[1], shareDeliveries=True, parallel=4, corrections=2,
                agents=[dict(id=i, name=str(i), role="Agente", model="m", provider="codex",
                             boss=b, skills=[], style="", directive="", memory="")
                        for i,b in enumerate(bosses,1)])
    return dict(data, **options)


def answer(text='hecho', **fields):
    return dict(answer=json.dumps(dict(dict(respuesta=text,resumen='Resumen '+text),**fields)),
                usage={'input':3,'output':2,'total':5})


def assign(context):
    return answer(delegar=[dict(id=x['id'],tarea='Objetivo '+x['name'])
                           for x in context['subordinados']])


def revise(i):
    return answer(decision='corregir', corregir=[dict(id=i,tarea='Añade evidencia')])


def done(s, key='a'):
    with s.cv:
        ok=s.cv.wait_for(lambda: key not in s.active or s.fault,timeout=4)
        assert ok and not s.fault
    return s.snapshot(key)


class Autonomy(unittest.TestCase):
    def launch(self, fn, d=None):
        with patch.object(motor, 'invoke', lambda p,m,t,c,stop:fn(c)), Scheduler(':memory:') as s:
            s.submit('a', motor.Run(d or team()))
            return done(s)

    def test_siblings_parallel_and_review_after_both(self):
        both = threading.Barrier(2,timeout=2)
        calls=[]
        def ask(c):
            name=c['perfil']['name']
            calls.append(c)
            if name=='1':
                if c['fase']=='encargo':
                    return assign(c)
                if c['rondas_disponibles']==2:
                    return revise(2)
                return answer('integrado',decision='aprobar')
            if c['fase']=='corrección':
                return answer('v2',delegar=[dict(id=3,tarea='invasión')])
            both.wait()
            return answer('v1 '+name)
        r=self.launch(ask)
        self.assertFalse(r['failed'])
        self.assertEqual(len(calls),6)
        self.assertEqual([x['entrega'] for x in calls[3]['entregas']],['v1 2','v1 3'])
        self.assertEqual(calls[4]['entrega_anterior'],'v1 2')
        self.assertEqual(calls[4]['indicacion'],'Añade evidencia')
        self.assertEqual(calls[4]['perfil']['memory'],'Resumen v1 2')
        self.assertEqual(calls[4]['subordinados'],[])
        self.assertEqual([x['entrega'] for x in calls[5]['entregas']],['v2','v1 3'])
        self.assertEqual([x['agent'] for x in r['events'] if x['kind']=='correction'],[2])
        self.assertEqual(sum(x['usage']['total'] for x in r['events'] if x['kind']=='usage'),30)

    def test_nested_and_per_run_limit(self):
        live=peak=0
        lock=threading.Lock()
        def ask(c):
            nonlocal live,peak
            with lock:
                live+=1
                peak=max(live,peak)
            time.sleep(.03)
            with lock:
                live-=1
            if c['fase']=='revisión':
                if c['rondas_disponibles']==2:
                    return revise(c['entregas'][0]['id'])
                return answer('final', decision='aprobar')
            return assign(c)
        r=self.launch(ask,team((0,1,1,2,2,3,3),parallel=2))
        self.assertFalse(r['failed'])
        self.assertEqual(peak,2)
        self.assertEqual(r['calls'],16)
        self.assertEqual(r['events'][-1]['agent'],1)

    def test_global_capacity_and_idempotency(self):
        gate, full = threading.Event(),threading.Event()
        live=peak=0
        lock=threading.Lock()
        def ask(p,m,t,c,stop):
            nonlocal live,peak
            with lock:
                live+=1
                peak=max(live,peak)
                if live==4:full.set()
            if c['perfil']['name']!='1':gate.wait(timeout=2)
            with lock:live-=1
            return answer(decision='aprobar') if c['fase']=='revisión' else assign(c)
        with patch.object(motor,'invoke',ask),Scheduler(':memory:') as s:
            for k in ['a','b','c','d']:
                s.submit(k,motor.Run(team(projectKey=k)))
                s.submit(k,motor.Run(team(projectKey=k)))
            with self.assertRaises(Conflict):s.submit('x',motor.Run(team(projectKey='x')))
            self.assertTrue(full.wait(timeout=2))
            gate.set()
            for k in ['a','b','c','d']:
                self.assertEqual(done(s,k)['calls'],4)
            self.assertEqual(peak,4)
            s.submit('a',motor.Run(team(projectKey='a')))
            self.assertEqual(done(s)['calls'],4)
            with self.assertRaises(Conflict):s.submit('a',motor.Run(team(task='distinta')))

    def test_direct_review(self):
        seen=[]
        def ask(c):
            seen.append((c['perfil']['name'],c['fase']))
            if c['fase']=='revisión':
                return revise(2) if c['rondas_disponibles']==2 else answer(decision='aprobar')
            return answer()
        r=self.launch(ask,team((0,1), roots=[2],reviewer=1))
        self.assertFalse(r['failed'])
        self.assertEqual(seen,[('2','encargo'),('1','revisión'),('2','corrección'),('1','revisión')])

    def test_invalid_or_unbounded(self):
        for d in [team(corrections=4),team(parallel=True),team(parallel=0),team(budget=15),
                  team(roots=[3],reviewer=2),team((0,1,0)),team(shareDeliveries='true')]:
            with self.assertRaises(ValueError):motor.Run(d)
        for response in [revise(1),revise(200),answer(),answer(decision='escalar'),
                         answer(decision='aprobar',corregir=[{'id':2}]),
                         answer(decision='corregir',corregir=[{'id':2,'tarea':'a'}]*2)]:
            r=self.launch(lambda c:response if c['fase']=='revisión' else assign(c))
            self.assertTrue(r['failed'])
            self.assertEqual(r['calls'],4)
            self.assertEqual(r['events'][-1]['kind'],'error')

    def test_correction_ceiling_and_budget(self):
        def ask(c):
            return revise(2) if c['fase']=='revisión' else assign(c)
        for n in range(4):
            r=self.launch(ask,team(corrections=n))
            self.assertTrue(r['failed'])
            self.assertEqual(r['calls'],4+2*n)
            self.assertIn('Límite',r['events'][-1]['body'])
        for n in range(1,6):
            r=self.launch(ask,team(budget=n))
            self.assertEqual(r['calls'],n)
            self.assertTrue(r['failed'])

    def test_missing_summary_does_not_leak_or_pass(self):
        seen=[]
        def ask(c):
            seen.append(c)
            if c['perfil']['name']=='2':return answer('privado',resumen='')
            if c['fase']=='revisión':return answer(decision='aprobar')
            return assign(c)
        r=self.launch(ask)
        self.assertTrue(r['failed'])
        self.assertNotIn('privado',str(seen))
        self.assertFalse(any(x['kind']=='review' for x in r['events']))

    def test_abrupt_exit_keeps_committed_sibling(self):
        # Salida del proceso sin close(), con una entrega confirmada y su hermana en vuelo.
        process = """
import os, sys, time
sys.path.insert(0,'tests')
from autonomia_test import *
def invoke(p,m,t,c,stop):
    if c['perfil']['name']=='3':
        stop.wait(10)
    return assign(c)
motor.invoke=invoke
s=Scheduler(sys.argv[1])
s.submit('a',motor.Run(team()))
with s.cv:
    ready=s.cv.wait_for(lambda: any(e['kind']=='report' and e['agent']==2 for e in s.active['a'].events)
                       and s.active['a'].nodes[3]['status']=='running',timeout=5)
    os._exit(0 if ready else 1)
"""
        seen=[]
        def ask(p,m,t,c,stop):
            seen.append(c['perfil']['name'])
            return answer(decision='aprobar')
        with tempfile.TemporaryDirectory() as d:
            db=Path(d)/'state.db'
            subprocess.run([sys.executable,'-B','-c',process,str(db)],check=True,timeout=10,
                           cwd=Path(__file__).resolve().parents[1])
            with patch.object(motor,'invoke',ask),Scheduler(db) as s:
                result=done(s)
                self.assertEqual(seen,['3','1'])
                self.assertEqual(result['recoveries'],1)
                self.assertEqual(result['calls'],5)
                self.assertFalse(result['failed'])
                self.assertEqual(s.snapshot('a',4)['events'],result['events'][4:])

    def test_interruption_never_raises_the_cap(self):
        run=motor.Run(team(budget=1))
        run.claim()
        run.recover()
        self.assertTrue(run.failed and run.done)
        self.assertIsNone(run.claim())
        run=motor.Run(team())
        for _ in range(motor.MAX_RECOVERIES+1):
            run.claim()
            run.recover()
        self.assertTrue(run.done and run.failed)
        self.assertEqual(run.state['calls'],motor.MAX_RECOVERIES+1)

    def test_pause_resume_stop_and_recovery(self):
        running=threading.Event()
        cancelling=threading.Event()
        calls=[]
        def ask(p,m,t,c,stop):
            if cancelling.is_set():
                stop.wait(3)
                raise RuntimeError()
            name=c['perfil']['name']
            calls.append(name)
            if name=='2' and calls.count('2')==1:
                running.set()
                stop.wait(3)
                raise RuntimeError()
            if c['fase']=='revisión':return answer(decision='aprobar')
            return assign(c)
        with tempfile.TemporaryDirectory() as d,patch.object(motor,'invoke',ask):
            path=Path(d)/'state.db'
            with Scheduler(path) as s:
                s.submit('a',motor.Run(team(parallel=1)))
                self.assertTrue(running.wait(2))
                s.control('a','/pause')
                with self.assertRaises(Conflict):s.submit('b',motor.Run(team()))
            with Scheduler(path) as s:
                self.assertTrue(s.snapshot('a')['paused'])
                self.assertEqual(calls,['1','2'])
                s.control('a','/resume')
                result=done(s)
                self.assertEqual(calls,['1','2','2','3','1'])
                self.assertEqual(result['recoveries'],1)
                self.assertFalse(result['failed'])
                # Mantener b en curso hasta /stop, incluso si el hilo de trabajo se adelanta.
                cancelling.set()
                s.submit('b',motor.Run(team()))
                s.control('b','/stop')
            with Scheduler(path) as s:
                self.assertEqual(result,s.snapshot('a'))
                self.assertTrue(s.snapshot('b')['stopped'])
                self.assertFalse(s.active)
                self.assertEqual(s.db.execute('SELECT count(payload) FROM runs').fetchone()[0],0)


if __name__=='__main__':unittest.main()
