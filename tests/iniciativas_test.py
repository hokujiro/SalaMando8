"""Simula proveedores y Pinterest. Nunca requiere credenciales ni publica."""
import base64
import copy
import json
from pathlib import Path
import tempfile
import time
import unittest
from unittest.mock import patch
from uuid import uuid4

from autonomia_test import Scheduler, answer, motor
import cine
import iniciativas
import produccion
import tableros

PLAN=dict(nombre='Auditoría',analisis='Comprobar el catálogo',propuesta='Validar el inventario',
          criterios='Sin duplicados',entrega='CSV',video=False,tokensTommy=12000,estrategia='Validar dos veces',
          equipo=[dict(nombre='Luz',rol='Datos',motivo='Inventario',skill='Revisar datos',jefe=0,tokens=9000,proveedor='claude')],
          pasos=[dict(titulo='Recuento',agente=1,vueltas=1,control='¿Se contó?',tarea='Contar registros',depende=[]),
                 dict(titulo='Revisión',agente=1,vueltas=2,control='¿Se comprobó?',tarea='Comparar',depende=[1])])
SKETCH=dict(titulo='Estilo',tarjetas=[dict(ref=1,titulo='Ejemplo',nota='Probar'),dict(titulo='Otra')])
RESULT=dict(resumen='Preparado',verificacion='Suma correcta',pendientes='',archivos=[dict(nombre='datos.csv',contenido='a,b\n1,2\n')])

class Plans(unittest.TestCase):
    def test_validation(self):
        for key,bad in [('depende',[2]),('depende',[0]),('depende',[1,1]),('agente',2),('agente',True),
                        ('vueltas',0),('vueltas',9),('vueltas',True),('control','')]:
            plan=copy.deepcopy(PLAN)
            plan['pasos'][1][key]=bad
            with self.assertRaises(cine.FilmError):iniciativas.validate(plan,['claude'],0)
        with self.assertRaises(cine.FilmError):iniciativas.deliver(dict(RESULT,archivos=[dict(nombre='../fuera.txt',contenido='a')]))
        with self.assertRaises(cine.FilmError):iniciativas.sources([dict(file='../entrada')],Path('.'),None)
        with self.assertRaises(cine.FilmError):iniciativas.sources([dict(url='file:///Users')],Path('.'),None)
        groups=list(iniciativas.batches([dict(preview='foto')]*31))
        self.assertEqual(list(map(len,groups)),[6,6,6,6,6,1])

    def test_no_visual_dependency_and_workspace(self):
        with tempfile.TemporaryDirectory() as d,Scheduler(Path(d)/'db') as s, \
             patch.object(produccion,'connections',return_value={'claude':dict(status='Sesión iniciada')}), \
             patch.object(cine,'BLENDER','/inexistente'),patch.object(cine,'render') as render, \
             patch.object(produccion,'invoke') as planner,patch.object(motor,'invoke') as worker:
            method=dict(resumen='Plan',pasos=[dict(numero=i,acciones=['Leer','Comparar'],decision='Verificar',prueba='Totales') for i in [1,2]])
            replies=iter([PLAN,method,dict(aprobar=False,motivo='Revisar'),method,dict(aprobar=True,motivo='Listo'),RESULT])
            def give_note(*args,**kwargs):
                if planner.call_count==2:
                    studio.handle(dict(action='guide',id=key,agent=2,note='Usa un recuento por lotes'))
                return dict(answer=json.dumps(next(replies)),usage=dict(input=3,output=2,total=5))
            planner.side_effect=give_note
            worker.side_effect=[answer(herramienta={'tipo':'leer','ruta':'fuente.txt'}),answer('Datos correctos',decision='sí'),answer(aprobar=True,motivo='Comprobado'),answer('Incompleto',decision='no'),answer('Verificados',decision='sí',tablero=SKETCH,decision_publica='Cumple'),answer(aprobar=True,motivo='Listo')]
            root=Path(d)/'proyecto'
            root.mkdir()
            (root/'fuente.txt').write_text('123')
            studio=produccion.Studio(Path(d)/'estudio',s)
            key=str(uuid4())
            def wait(stage):
                for _ in range(120):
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
                self.assertFalse(worker.called)
                studio.handle(dict(action='approve',id=key,version=j['version'],name='Catálogo',parallel=2,
                                   plan=j['plan'],models=[dict(provider='claude',model='')],options={'tokens':5000},
                                   workspace=dict(root=str(root),grants={'2':['read']},commands=[],tests=[]),toolLimit=2))
                done=wait('done')
                self.assertEqual(done['boards'][0]['autor'],'Luz')
                self.assertEqual(done['delivery'],RESULT)
                self.assertTrue(done['methods']['2']['approved'])
                self.assertIn('Usa un recuento por lotes',planner.call_args_list[2].args[3]['indicaciones_direccion'])
                self.assertIn('Usa un recuento por lotes',worker.call_args_list[0].args[3]['iniciativa']['indicaciones_direccion'])
                self.assertEqual(done['methods']['2']['revision'],'Revisar')
                self.assertEqual(worker.call_args_list[-2].args[3]['iniciativa']['metodo_aprobado']['numero'],2)
                run=s.snapshot(done['runs'][0]['key'])
                self.assertEqual(run['loops']['s2']['iteration'],2)
                self.assertEqual([e['choice'] for e in run['events'] if e['kind']=='report'][-1],'Cumple')
                self.assertNotIn('Incompleto',str(planner.call_args_list[-1].args[3]))
                self.assertEqual([r['agent'] for r in done['calls']],[1,2,1,2,1,1])
                self.assertIn('123',str(worker.call_args_list[1]))
                self.assertIn('Datos correctos',str(worker.call_args_list[-2]))
                self.assertFalse(render.called)
                self.assertEqual(done['workspace']['grants'],{'2':['read']})
            finally:studio.close()

class Pins(unittest.TestCase):
    def test_only_known_images(self):
        for url in ['https://i.pinimg.com.evil.test/a.png','https://127.0.0.1/','file:///tmp/img']:
            self.assertFalse(tableros.preview({'media':{'images':{'600x':{'url':url}}}}))
        bad=tableros.board(dict(titulo='muestra',tarjetas=[dict(ref=4,colores=['red','url(x)','none'],formas=[['rect',0,0,50,80,900]])]),1)
        self.assertEqual(bad['tarjetas'][0]['ref'],0)
        self.assertEqual(bad['tarjetas'][0]['formas'],[])

    def test_board_import_publish_once_and_disconnect(self):
        service=tableros.Pinterest()
        calls=[]
        def remote(url,token,data):
            self.assertEqual(token,'token-simulado')
            calls.append((url,data))
            if url.endswith('user_account'):return b'{"username":"usuario"}'
            if '/boards?' in url:return b'{"items":[{"name":"Estilos","id":"45"}],"bookmark":"next"}'
            if '/boards/45/pins?' in url:return b'{"items":[{"id":"50","media":{"images":{"600x":{"url":"https://i.pinimg.com/a.jpg"}}}}]}'
            if url.endswith('/boards'):return b'{"id":"20","privacy":"SECRET"}'
            return b'{"id":"18"}'
        with patch.object(tableros,'fetch',side_effect=remote),tempfile.TemporaryDirectory() as d:
            service.handle(dict(action='connect',token='token-simulado'))
            self.assertEqual(service.handle(dict(action='boards'))['bookmark'],'next')
            pin=service.handle(dict(action='pins',board='45'))['items'][0]
            refs=iniciativas.sources([dict(pin=pin['pin'])],Path(d),service)
            cards=tableros.board(SKETCH,1)
            data=dict(account='usuario',confirm=False,images=[None,base64.b64encode(b'\xff\xd8\xffimage').decode()])
            def publish():return service.publish(data,cards,refs,Path(d),0)
            with self.assertRaises(cine.FilmError):publish()
            self.assertEqual(len(calls),3)
            data['confirm']=True
            self.assertEqual(publish()['done'],2)
            self.assertEqual(publish()['done'],2)
            self.assertEqual(len(calls),6)
            self.assertEqual(calls[3][1]['privacy'],'SECRET')
            self.assertTrue(calls[4][0].endswith('/pins/50/save'))
            self.assertEqual(calls[5][1]['media_source']['source_type'],'image_base64')
            self.assertNotIn('token-simulado',(Path(d)/'pinterest-0.json').read_text())
            service.handle(dict(action='disconnect'))
            self.assertIsNone(service.token)
            with self.assertRaises(cine.FilmError):service.pin('50')

    def test_never_post_to_unconfirmed_privacy(self):
        service=tableros.Pinterest()
        service.account='usuario'
        with patch.object(service,'api',return_value=dict(id='56',privacy='PUBLIC')) as api,tempfile.TemporaryDirectory() as d:
            for _ in range(2):
                with self.assertRaises(cine.FilmError):
                    service.publish(dict(account='usuario',confirm=True,images=[None]),tableros.board(dict(titulo='T',tarjetas=[dict(ref=1)]),1),[dict(pin='1')],Path(d),0)
            self.assertEqual(api.call_count,1)
