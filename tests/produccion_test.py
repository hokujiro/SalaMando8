"""Pruebas en local del consentimiento, reanudación, límites y validación del estudio."""
import json
import sys
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch
from uuid import uuid4

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import cine
import motor
import produccion as prod
from scheduler import Scheduler, Conflict

OPTIONS=dict(seconds=8,size=360,voice=False,format='vertical',gate=False,tokens=0)
PLAN=dict(nombre='Rodaje',analisis='Comercios',propuesta='Dos escenas',criterios='Luz',equipo=[
    dict(nombre=n,rol=n,skill='Arte',motivo='Necesario',tarea='Crear',jefe=b,proveedor='codex',modelo='')
    for n,b in [('Jefatura',0),('Arte',1),('Música',1)]])
SPEC=json.loads(Path(__file__).with_name('montaje-demo.json').read_text())


def result(data):
    return dict(answer=json.dumps(data),usage=dict(input=3,output=2,total=5))


class Video(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root=Path(tmp.name)
        self.key=str(uuid4())
        self.folder=self.root/self.key
        self.folder.mkdir()
        (self.folder/'entrada.video').write_bytes(b'test')
        (self.folder/'muestra.jpg').write_bytes(b'test')
        self.scheduler=Scheduler(':memory:')
        self.addCleanup(self.scheduler.close)
        self.flags=[True]
        self.renders=[]
        self.broken=False
        def ask(p,m,t,c,stop,images):
            if t==prod.PLAN:return result(PLAN)
            if t.startswith(prod.REVIEW):
                assert len(images)==2
                return result(dict(aprobar=self.flags.pop(0),informe='Ajustar luz'))
            assert t.startswith(cine.SPEC) and len(c['entregas'])==3
            if self.broken:
                self.broken=False
                return result({})
            return result(SPEC)
        def render(folder,spec,opts,pilot,stop,notify):
            self.renders.append(pilot)
            return dict(width=360,height=640,seconds=8,audio=True)
        for tool in ('FFMPEG','PROBE','BLENDER'):
            mock=patch.object(cine,tool,sys.executable)
            mock.start()
            self.addCleanup(mock.stop)
        for obj,name,kwargs in [
            (cine,'analyse',dict(return_value=dict(cortes=[]))),
            (prod,'connections',dict(return_value={'codex':dict(status='Sesión iniciada')})),
            (prod,'invoke',dict(side_effect=ask)),
            (motor,'invoke',dict(return_value=result(dict(respuesta='Plano A',resumen='Listo')))),
            (cine,'render',dict(side_effect=render))]:
            mock=patch.object(obj,name,**kwargs)
            mock.start()
            self.addCleanup(mock.stop)
        self.studio=prod.Studio(self.root,self.scheduler)
        self.addCleanup(lambda:self.studio.close())

    def send(self,action,**kw):
        return self.studio.handle(dict(id=self.key,action=action,**kw))

    def wait(self,stage):
        for _ in range(500):
            with self.studio.lock:
                if self.key not in self.studio.workers:
                    j=self.send('get')
                    self.assertEqual(j['stage'],stage,j.get('error'))
                    return j
            time.sleep(.01)
        self.fail('Tiempo de espera agotado')

    def request(self):
        self.send('new',origin='home',owner=1,brief='Encargo',options=OPTIONS,provider='codex')
        return self.wait('proposal')

    def approve(self,j):
        return self.send('approve',version=j['version'],options=OPTIONS,name='Corto',
                         models=[dict(provider='codex',model='')]*3)

    def test_no_team_before_approval_or_after_rejection(self):
        j=self.request()
        self.assertFalse(j['approved'])
        self.assertEqual(j['runs'],[])
        self.send('changes',version=j['version'],note='Replantear')
        fresh=self.wait('proposal')
        with self.assertRaises(Conflict):self.approve(j)
        self.send('discard',version=fresh['version'])
        self.assertFalse((self.folder/'entrada.video').exists())
        self.assertFalse(motor.invoke.called)
        self.assertEqual(self.renders,[])

    def test_automatic_work_and_json_repair(self):
        self.broken=True
        j=self.request()
        self.approve(j)
        with self.assertRaises(Conflict):self.approve(j)
        done=self.wait('done')
        self.assertEqual(len(done['calls']),4)
        self.assertEqual(done['calls'][0]['project'],'home')
        self.assertEqual(done['calls'][-1]['project'],self.key)
        self.assertEqual(self.renders,[True,False])
        self.assertEqual(motor.invoke.call_count,3)
        self.assertEqual(len(done['runs']),1)

    def test_second_failed_review_requires_human(self):
        self.flags=[False,False]
        self.approve(self.request())
        j=self.wait('gate')
        self.assertEqual(self.renders,[True,True])
        self.send('accept',version=j['version'])
        self.wait('done')
        self.assertEqual(self.renders,[True,True,False])

    def test_resume_after_approval(self):
        self.studio.close()
        self.studio=prod.Studio(self.root,self.scheduler)
        j=self.request()
        with patch.object(self.studio,'launch'):
            self.approve(j)
        self.studio.close()
        self.studio=prod.Studio(self.root,self.scheduler)
        done=self.wait('done')
        self.assertEqual(len(done['runs']),1)
        self.assertEqual(motor.invoke.call_count,3)

    def test_interrupted_paid_call_does_not_repeat(self):
        self.request()
        self.studio.save(self.studio.jobs[self.key],stage='planning',pending=True)
        self.studio.close()
        self.studio=prod.Studio(self.root,self.scheduler)
        j=self.wait('error')
        self.assertEqual(j['resume'],'planning')
        self.assertEqual(prod.invoke.call_count,1)
        self.send('retry',version=j['version'])
        self.wait('proposal')

    def test_untrusted_models_and_paths(self):
        with self.assertRaises(cine.FilmError):prod.model('--exec')
        with self.assertRaises(cine.FilmError):self.studio.handle(dict(action='get',id='../test'))
        with self.assertRaises(cine.FilmError):prod.validate_plan(dict(PLAN,equipo=[PLAN['equipo'][2]]),['codex'])
        with self.assertRaises(cine.FilmError):cine.validate(dict(SPEC,planos=[dict(SPEC['planos'][0],espacio=-1)]*2))
        with self.assertRaises(cine.FilmError):cine.validate(dict(SPEC,espacios=[dict(SPEC['espacios'][0],tipo='python')]))
        with self.assertRaises(cine.FilmError):prod.options(dict(OPTIONS,seconds=181))
        for pilot in [True,False]:
            shots=cine.timeline(SPEC,13,pilot)
            self.assertEqual(sum(s['end']-s['start']+1 for s in shots),312)
