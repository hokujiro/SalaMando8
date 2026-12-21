"""Dirección visual con visto bueno, autocorrección en Blender y memoria visual. Sin red, cuentas ni Blender."""
import copy
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch
from uuid import uuid4

from autonomia_test import Scheduler, answer, done, motor
import biblioteca
import cine
import direccion
import exploracion
import produccion
import supervision
from iniciativas_test import PLAN, RESULT

LOOK=dict(concepto='Low poly cálido de taller',paleta=['#112233','#ffbb44','#f4eedd'],formas='Bloques',materiales='Mate',
          luz='Atardecer',camara='Órbita lenta',evitar='Realismo',claves=[4],
          hallazgos=[dict(titulo='Tienda low poly',url='https://www.pinterest.com/pin/1/',fuente='Pinterest',tomar='Paleta'),
                     dict(titulo='Sin protocolo',url='http://inseguro.test/',tomar='Nada'),
                     dict(titulo='Baile',url='https://vimeo.com/2',fuente='Vimeo',tomar='Cámara')])


def blender(folder):
    tommy=dict(id=1,name='Tommy Tomato',role='Coordinación',provider='codex',model='',style='',skills=[],directive='',memory='',boss=0)
    step=dict(id='s1',agent=2,title='Modelo',task='Modela un cubo',join='all',question='¿Se ve el cubo?',deps=[])
    return dict(project='Demo',projectKey='demo',idea='',task='Haz un cubo',meeting=False,roots=[2],parallel=2,memoryMode='team',
                agents=[dict(id=2,name='Ana',role='3D',model='',provider='codex',boss=1,skills=[],style='',directive='',memory='')],
                workflow=dict(name='Demo',steps=[step]),
                iniciativa=dict(referencias=0,metodos={},controles={'1':'¿Se ve el cubo?'},indicaciones=[],
                                direccion_visual=dict(concepto='Azul mate')),
                studio=dict(folder=str(folder),items=[],modes={'s1':'modulo'},keys=[],tommy=tommy,
                            opts=dict(seconds=4,size=360,format='vertical')))


class Workshop(unittest.TestCase):
    def test_author_fixes_errors_and_renders_before_the_boss(self):
        calls,renders=[],[]
        replies=iter([answer(blender='uno',resumen='Cubo'),answer(blender='dos',resumen='Arreglo'),
                      answer(blender='tres',resumen='Más grande'),answer('Cubo listo',decision='sí',decision_publica='Se ve'),
                      answer(aprobar=True,motivo='Cumple la dirección')])
        def ask(provider,model,prompt,context,stop,images=()):
            calls.append((prompt,copy.deepcopy(context)))
            return next(replies)
        def render(folder,step,attempt,base,code,frames,opts,stop):
            renders.append((attempt,code))
            if code=='uno':raise cine.FilmError('NameError: cubo')
            return dict(previews=['bpy-s1-%d-1.jpg'%attempt],frames=[1],script='bpy-s1-%d.py'%attempt,scene='bpy-s1-%d.blend'%attempt,
                        objects=[dict(nombre='Cubo',tipo='MESH',pos=[0,0,0],dim=[2,2,2])])
        with tempfile.TemporaryDirectory() as d,patch.object(motor,'invoke',ask), \
             patch.object(supervision.taller,'preview',render),Scheduler(':memory:') as s:
            s.submit('a',motor.Run(blender(d)))
            run=done(s)
        self.assertFalse(run['failed'])
        self.assertEqual(renders,[(1,'uno'),(2,'dos'),(3,'tres')])
        self.assertEqual([p for p,_ in calls[:2]],[supervision.CODE+calls[0][0][len(supervision.CODE):]]*2)
        retry=calls[1][1]['taller']
        self.assertEqual((retry['error'],retry['corregir'],retry['ejecuciones_restantes']),('NameError: cubo','uno',2))
        last=calls[3][1]['taller']
        self.assertTrue(calls[3][0].startswith(supervision.SELF))
        self.assertEqual((last['codigo_actual'],last['ejecuciones_restantes'],last['vistas']),('tres',0,['bpy-s1-3-1.jpg']))
        # El responsable juzga las vistas con la dirección aprobada y no paga el código.
        prompt,check=calls[4]
        self.assertEqual(prompt,supervision.CHECK)
        self.assertEqual(check['direccion_visual'],dict(concepto='Azul mate'))
        self.assertNotIn('tres',json.dumps(check))
        self.assertEqual(check['adjuntos'],['bpy-s1-3-1.jpg'])
        report=[e for e in run['events'] if e['kind']=='report'][-1]
        self.assertEqual(report['script'],'bpy-s1-3.py')
        self.assertNotIn('objects',json.dumps([e for e in run['events'] if e['kind']=='preview']))

    def test_no_fourth_execution_and_inherited_inventory(self):
        replies=iter([answer(blender='c%d'%n,resumen='v') for n in range(1,5)])
        def render(folder,step,attempt,*rest):
            return dict(previews=['bpy-s1-%d-1.jpg'%attempt],frames=[1],script='a.py',scene='a.blend',objects=[])
        with tempfile.TemporaryDirectory() as d,patch.object(motor,'invoke',lambda *a,**k:next(replies)), \
             patch.object(supervision.taller,'preview',render),Scheduler(':memory:') as s:
            s.submit('a',motor.Run(blender(d)))
            run=done(s)
        self.assertTrue(run['failed'])
        self.assertEqual(sum(e['kind']=='preview' for e in run['events']),supervision.TRIES)
        cfg=dict(items=[dict(numero=n) for n in (1,2,3,4,5)],keys=[9,4,2])
        self.assertEqual(biblioteca.keys(cfg),[4,2])
        self.assertEqual(biblioteca.keys(dict(cfg,keys=[])),[1,2])


class Look(unittest.TestCase):
    def test_validation_and_links(self):
        value=direccion.look(dict(LOOK,concepto='c'*2000,claves=[4,4,0,'1',2]),4)
        self.assertEqual(len(value['concepto']),900)
        self.assertEqual(value['claves'],[4,2])
        self.assertEqual([h['url'] for h in value['hallazgos']],['https://www.pinterest.com/pin/1/','https://vimeo.com/2'])
        with self.assertRaises(cine.FilmError):direccion.look(dict(LOOK,paleta=['rojo','#000000','#ffffff']),0)
        for url in ['http://a.test/','https://usuario@a.test/','https://a.test:8443/','file:///etc/passwd','https://a.test/ x']:
            with self.assertRaises(cine.FilmError):exploracion.link(url)
        for host in ['127.0.0.1','localhost','10.0.0.4','169.254.169.254','::1']:
            self.assertFalse(exploracion.public(host))
        with patch.object(exploracion,'get') as get:
            self.assertFalse(exploracion.thumbnail('https://127.0.0.1/a.jpg',Path('nada.jpg'),None))
            get.side_effect=cine.FilmError('x')
            self.assertFalse(exploracion.thumbnail('https://a.test/pagina',Path('nada.jpg'),None))
        page=b'<html><meta name="x" content="y"><meta content="/img/a.jpg?b=1&amp;c=2" property="og:image"></html>'
        self.assertEqual(exploracion.picture(page,'https://a.test/p/1'),'https://a.test/img/a.jpg?b=1&c=2')

    def test_director_proposes_and_direccion_approves(self):
        plan=dict(copy.deepcopy(PLAN),directorVisual=1)
        with tempfile.TemporaryDirectory() as d,Scheduler(Path(d)/'db') as s, \
             patch.object(produccion,'connections',return_value={'claude':dict(status='Sesión iniciada')}), \
             patch.object(cine,'BLENDER','/inexistente'),patch.object(produccion,'invoke') as planner, \
             patch.object(motor,'invoke') as worker,patch.object(exploracion,'thumbnail') as thumbnail:
            method=dict(resumen='Plan',pasos=[dict(numero=i,acciones=['Leer'],decision='Verificar',prueba='Totales') for i in [1,2]])
            planner.side_effect=[dict(answer=json.dumps(v),usage=dict(input=3,output=2,total=5)) for v in
                                 [plan,LOOK,dict(LOOK,concepto='Más oscuro y sobrio'),method,dict(aprobar=True,motivo='Listo'),RESULT]]
            worker.side_effect=[answer('Datos',decision='sí'),answer(aprobar=True,motivo='Bien'),
                                answer('Verificados',decision='sí'),answer(aprobar=True,motivo='Bien')]
            def save(url,dest,stop):
                if 'vimeo' in url:return False
                dest.write_bytes(b'\xff\xd8\xff')
                return True
            thumbnail.side_effect=save
            studio=produccion.Studio(Path(d)/'estudio',s)
            key=str(uuid4())
            def wait(stage):
                for _ in range(160):
                    with studio.lock:
                        if not studio.workers:
                            job=studio.handle(dict(action='get',id=key))
                            self.assertEqual(job['stage'],stage,job.get('error'))
                            return job
                    time.sleep(.05)
                self.fail('Tiempo agotado')
            try:
                studio.handle(dict(action='new',id=key,origin='home',provider='claude',owner=1,brief='Inventario',refs=[]))
                j=wait('proposal')
                self.assertEqual(j['plan']['directorVisual'],1)
                studio.handle(dict(action='approve',id=key,version=j['version'],name='Catálogo',parallel=2,
                                   plan=j['plan'],models=[dict(provider='claude',model='')],options={'tokens':0}))
                j=wait('look')
                # Nadie trabaja hasta que Dirección acepta la propuesta visual.
                self.assertFalse(worker.called)
                self.assertEqual(j['runs'],[])
                self.assertTrue(planner.call_args_list[1].kwargs['web'])
                self.assertEqual([h.get('preview') for h in j['look']['hallazgos']],['ref-900.jpg',None])
                self.assertEqual(studio.brief(key),'')
                with self.assertRaises(cine.FilmError):studio.handle(dict(action='look',id=key,version=j['version'],keep=[2]))
                studio.handle(dict(action='relook',id=key,version=j['version'],keep=[0],note='Más oscuro'))
                j=wait('look')
                again=planner.call_args_list[2].args[3]
                self.assertEqual((again['correccion'],again['anterior']['gustaron']),('Más oscuro',['Tienda low poly']))
                studio.handle(dict(action='look',id=key,version=j['version'],keep=[0,1],note='Sin texto en pantalla'))
                job=wait('done')
                self.assertEqual([r.get('preview') for r in job['refs']],['ref-1.jpg',None])
                self.assertTrue((Path(d)/'estudio'/key/'ref-1.jpg').is_file())
                self.assertFalse((Path(d)/'estudio'/key/'ref-900.jpg').exists())
                shown=worker.call_args_list[0].args[3]['iniciativa']['direccion_visual']
                self.assertEqual((shown['concepto'],shown['nota_direccion'],shown['claves'],shown['director']),
                                 ('Más oscuro y sobrio','Sin texto en pantalla',[1],'Luz'))
                self.assertEqual(worker.call_args_list[1].args[3]['direccion_visual'],shown)
                self.assertEqual(planner.call_args_list[3].args[3]['direccion_visual'],shown)
                brief=json.loads(studio.brief(key))
                self.assertEqual(brief['direccion_visual']['nota_direccion'],'Sin texto en pantalla')
                self.assertEqual(brief['referencias'][0]['numero'],1)
                run=motor.Run(dict(project='Catálogo',projectKey=key,idea='',task='Cartel',meeting=False,roots=[1],visualBrief=studio.brief(key),
                                   agents=[dict(id=1,name='Luz',role='Arte',model='',provider='claude',boss=0,skills=[],style='',directive='',memory='')]))
                self.assertEqual(run.claim()[1]['memoria_visual'],studio.brief(key))
            finally:studio.close()


if __name__=='__main__':
    unittest.main()
