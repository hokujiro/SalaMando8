"""Memoria por proyecto, recuperación y controles. No usa cuentas."""
import json
from pathlib import Path
import tempfile
import threading
import unittest
import uuid
from unittest.mock import patch
from autonomia_test import team, answer, done, motor, Scheduler, assign, revise
from memoria import MemoryConflict
from procesos_test import step, flow
import sala


def single(i=1, **fields):
    cfg=team((0,),memoryMode='team',**fields)
    cfg['roots']=[i]
    cfg['agents'][0].update(id=i,name=str(i))
    return cfg


def note(text,public=True):
    return dict(tipo='decision',titulo='Decisión técnica',texto=text,compartir=public)


class Knowledge(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.db=Path(tmp.name)/'sala.db'
        self.s=Scheduler(self.db)
        self.addCleanup(lambda:self.s.close())

    def mem(self,action='list',project='demo',**kwargs):
        return self.s.memories(dict(action=action,project=project,**kwargs))

    def insert(self,body,owner=1,shared=False,**options):
        return self.mem('create',owner=owner,kind='aprendizaje',body=body,title='',shared=shared,**options)['id']

    def invoke(self,cfg,callback,key=None):
        k=key or str(uuid.uuid4())
        with patch.object(motor,'invoke',lambda p,m,t,c,stop:callback(c)):
            self.s.submit(k,motor.Run(cfg))
            return done(self.s,k)

    def test_project_and_agent_isolation_after_restart(self):
        self.invoke(single(),lambda _:answer('ENTREGA PRIVADA',resumen='Último informe',
                    aprendizajes=[note('La cámara necesita un trípode'),note('Cámara propia en almacén',False)]))
        self.s.close()
        self.s=Scheduler(self.db)
        contexts=[]
        def ask(c):
            contexts.append(c)
            return answer()
        self.invoke(single(2,task='Preparar cámara'),ask)
        self.invoke(single(1,task='Preparar cámara'),ask)
        self.invoke(dict(single(task='Preparar cámara'),projectKey='otro'),ask)
        self.assertIn('trípode',str(contexts[0]))
        self.assertNotIn('almacén',str(contexts[0]))
        self.assertNotIn('Último informe',str(contexts[0]))
        self.assertIn('almacén',str(contexts[1]))
        self.assertEqual(contexts[1]['perfil']['memory'],'Último informe')
        self.assertNotIn('ENTREGA PRIVADA',str(contexts))
        self.assertFalse(contexts[2]['recuerdos'])
        self.assertEqual(contexts[2]['perfil']['memory'],'')
        self.assertEqual(self.mem(scope='team')['total'],1)
        self.assertEqual(self.mem(project='otro',scope='team')['total'],0)

    def test_manual_visibility_edit_archive_and_delete(self):
        k=self.insert('Parámetros de exposición')
        def change(version=1,**extra):
            return self.mem('update',id=k,body='Otro trípode',title='Rodaje',version=version,**extra)
        self.assertEqual(self.mem(query='exposicion')['total'],1)
        with self.assertRaises(MemoryConflict):self.mem('delete',project='other',id=k,version=1)
        change(shared=True)
        with self.assertRaises(MemoryConflict):change(shared=True)
        self.assertEqual(self.mem(query='exposicion')['total'],0)
        self.assertEqual(self.mem(query='TRIPODE')['total'],1)
        self.assertEqual(self.mem(project='other',ids=[k])['total'],0)
        self.assertFalse(self.mem('preview',mode='private',agents=[2],query='rodaje')[2]['notes'])
        change(2,shared=True,archived=True)
        self.assertFalse(self.mem('preview',mode='team',agents=[1,2],query='rodaje')[1]['notes'])
        self.assertEqual(self.mem(scope='archived')['total'],1)
        change(3,pinned=True)
        self.assertEqual(self.mem('preview',mode='team',agents=[1],query='nubes')[1]['notes'][0]['id'],k)
        self.mem('delete',id=k,version=4)
        self.assertFalse(self.mem(ids=[k])['items'])
        self.assertFalse(self.s.db.execute('SELECT * FROM memory_terms WHERE note=?',(k,)).fetchall())

    def test_automatic_query_and_explicit_search_bounded(self):
        for i in range(12):self.insert('cámara focal '+str(i)+' '+('x'*900))
        self.insert('Plan meteorológico para la tormenta')
        contexts=[]
        def ask(c):
            contexts.append(c)
            if len(contexts)==1:return answer(buscar_memoria='meteorologico')
            return answer()
        run=self.invoke(single(task='cámara',memorySearch=1),ask)
        self.assertEqual(run['calls'],2)
        self.assertEqual(run['searches'],1)
        self.assertEqual(len(contexts[0]['recuerdos']),3)
        self.assertLessEqual(sum(len(x['texto']) for x in contexts[0]['recuerdos']),1800)
        self.assertNotIn('tormenta',str(contexts[0]))
        self.assertIn('tormenta',str(contexts[1]))
        self.assertFalse(contexts[1]['memoria']['busquedas_disponibles'])
        self.assertEqual(len([e for e in run['events'] if e['kind']=='memory_read']),2)
        run=self.invoke(single(memorySearch=1),lambda c:answer(buscar_memoria='otra'))
        self.assertTrue(run['failed'])
        self.assertEqual(run['calls'],2)

    def test_off_private_and_no_spoofing(self):
        self.insert('Motivo secreto',owner=2,shared=True,pinned=True)
        private=dict(single(),memoryMode='private')
        contexts=[]
        def ask(c):
            contexts.append(c)
            return answer(aprendizajes=[dict(note('Nuevo'),owner=2,project='otro',pinned=True)])
        self.invoke(private,ask)
        self.assertEqual(self.mem(scope='team')['total'],1)
        self.assertEqual(self.mem(owner=1,scope='private')['total'],2)
        k=str(uuid.uuid4())
        self.invoke(dict(single(),memoryMode='off'),ask,k)
        self.assertNotIn('memoria',contexts[1])
        self.assertEqual(contexts[1]['perfil']['memory'],'')
        self.assertNotIn('secreto',str(contexts))
        self.assertFalse(self.mem('import',keys=[k])['count'])
        self.assertEqual(self.mem()['total'],3)
        private['agents'][0]['memory']='Inyectar una nota'
        with self.assertRaises(ValueError):motor.Run(private)
        for cfg in [dict(single(),memoryMode='equipo'),dict(single(),projectKey=''),
                    dict(single(),memoryMode='off',memorySearch=1),single(memorySearch=5)]:
            with self.assertRaises(ValueError):motor.Run(cfg)

    def test_long_fragments_pins_and_duplicates(self):
        self.insert('Fuente oficial',pinned=True)
        self.insert('contexto '*140+'Trípode de carbono')
        notes=self.mem('preview',mode='team',agents=[1],query='tripode')[1]['notes']
        self.assertIn('carbono',notes[1]['texto'])
        self.assertLessEqual(len(notes[1]['texto']),600)
        self.assertIn('Fuente oficial',notes[0]['texto'])
        self.invoke(single(),lambda _:answer(aprendizajes=[note('La misma nota'),note('La misma nota')]))
        self.assertEqual(self.mem(scope='team')['total'],1)

    def test_rejected_drafts_and_errors_not_promoted(self):
        def ask(c):
            if c['fase']=='revisión':
                if c['rondas_disponibles']==2:return revise(2)
                return answer('aprobada',decision='aprobar')
            if c['fase']=='corrección':return answer('nueva',aprendizajes=[note('definitiva')])
            if c['subordinados']:return assign(c)
            return answer('borrador',aprendizajes=[note('descartada')])
        run=self.invoke(team((0,1),memoryMode='team'),ask)
        self.assertFalse(run['failed'])
        items=str(self.mem())
        self.assertIn('definitiva',items)
        self.assertNotIn('descartada',items)
        self.assertNotIn('borrador',items)
        run=self.invoke(team((0,1),memoryMode='team'),lambda c:
              answer(decision='escalar') if c['fase']=='revisión' else
              assign(c) if c['subordinados'] else answer('incorrecto',aprendizajes=[note('inválida')]))
        self.assertTrue(run['failed'])
        self.assertNotIn('incorrecto',str(self.mem()))
        self.assertNotIn('inválida',str(self.mem()))

    def test_prior_import_and_forgotten_summary(self):
        k=str(uuid.uuid4())
        self.invoke(single(),lambda _:answer('primero'),k)
        # Reproduce un encargo anterior a la existencia de memory_runs.
        with self.s.db:
            self.s.db.execute('DELETE FROM memory_runs WHERE run=?',(k,))
            self.s.db.execute('DELETE FROM memories')
            self.s.db.execute('DELETE FROM memory_terms')
        self.assertEqual(self.mem('import',keys=[k,k])['count'],1)
        self.assertEqual(self.mem('import',project='otro',keys=[k])['count'],0)
        item=self.mem()['items'][0]
        self.mem('delete',id=item['id'],version=1)
        self.assertEqual(self.mem('import',keys=[k])['count'],0)
        self.assertIsNone(self.mem('preview',mode='team',agents=[1],query='primero')[1]['last'])

    def test_restart_after_search_before_delivery(self):
        self.insert('Informe de geología')
        contexts=[]
        signal=threading.Event()
        def ask(p,m,t,c,stop):
            contexts.append(c)
            if len(contexts)==1:return answer(buscar_memoria='geologia')
            if len(contexts)==2:
                signal.set()
                stop.wait(4)
                raise RuntimeError('interrumpido')
            return answer('final',aprendizajes=[note('Conservar una vez')])
        with patch.object(motor,'invoke',ask):
            self.s.submit('x',motor.Run(single(memorySearch=1)))
            self.assertTrue(signal.wait(4))
            self.s.close()
            self.s=Scheduler(self.db)
            run=done(self.s,'x')
        self.assertEqual(run['recoveries'],1)
        self.assertEqual(run['searches'],1)
        self.assertEqual(contexts[1],contexts[2])
        self.assertEqual(len([e for e in run['events'] if e['kind']=='memorized']),1)
        self.assertEqual(self.mem()['total'],3)

    def test_workflow_and_guest(self):
        cfg=flow(step('idea',1),step('fin',1,('idea','success')))
        cfg['agents'].append(team()['agents'][1])
        cfg.update(projectKey='demo',memoryMode='team',guests=[2],chatLimit=1)
        self.insert('Fijada para el equipo',shared=True,pinned=True)
        contexts=[]
        def ask(c):
            contexts.append(c)
            if len(contexts)==1:return answer(consultar=dict(id=2,mensaje='Opinión'))
            return answer('resultado '+str(len(contexts)))
        self.invoke(cfg,ask)
        self.assertNotIn('recuerdos',contexts[1])
        self.assertIn('Fijada',str(contexts[0]))
        self.assertEqual(contexts[-1]['perfil']['memory'],'Resumen resultado 3')
        self.assertEqual(self.mem(kind='resumen')['total'],2)

    def test_quick_ask_revalidates_preview(self):
        k=self.insert('Cámara nueva')
        notes=self.mem('preview',mode='team',agents=[1],query='Cámara')[1]
        args=dict(role='Diseño',history=[],question='Cámara',
                  memorySelection=dict(agent=1,project='demo',**notes))
        with patch.object(sala,'cli',return_value=True),patch.object(sala,'invoke',return_value={}) as send:
            sala.ask(args.copy(),self.s)
            self.assertIn('Cámara nueva',str(send.call_args.args[3]))
            self.mem('delete',id=k,version=1)
            with self.assertRaises(MemoryConflict):sala.ask(args.copy(),self.s)
            self.assertEqual(send.call_count,1)


if __name__=='__main__':
    unittest.main()
