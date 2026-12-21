"""Permisos y entregas de archivos con proyectos efímeros y proveedores simulados."""
from pathlib import Path
import tempfile
import threading
import unittest
import uuid
from unittest.mock import patch

from autonomia_test import team, answer, done, motor, Scheduler
from workspaces import (Workspace, WorkspaceError, RIGHTS, root_info, manifest, permissions,
                        authorize, recipes, verify_root)


def action(kind,**kwargs):
    return {'tipo':kind,**kwargs}


def req(kind,**kwargs):
    return answer(herramienta=action(kind,**kwargs))


class Folder(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.folder=Path(self.temp.name)
        self.root=self.folder/'Carpeta de trabajo'
        self.root.mkdir()
        (self.root/'fuente.txt').write_text('Hola\n')
        (self.root/'privado.env').write_text('oculto')
        (self.root/'.env').write_text('oculto')
        (self.root/'.git').mkdir()
        (self.root/'externo').symlink_to(self.folder)
        (self.root/'link').symlink_to(self.root/'fuente.txt')
        self.db=self.folder/'sala.sqlite'
        self.key=str(uuid.uuid4())
        self.cfg=dict(project='demo',root=str(self.root),grants={'1':list(RIGHTS)},
                      commands=['ls'],tests=['python3 -m unittest'])
        self.stop=threading.Event()
        self.params=dict(project='demo',key=self.key,agent=1)

    def test_permissions_are_independent(self):
        for kind in ('escribir','diff','reemplazar','estado','prueba','comando','historial','commit'):
            with self.assertRaises(WorkspaceError):
                authorize(action(kind),['read'])
        with self.assertRaises(WorkspaceError):
            authorize(action('comando',id=1),['read','test'])
        with self.assertRaises(WorkspaceError):
            authorize(action('prueba',id=1,cmd='ls'),list(RIGHTS))
        for invalid in [['commit'],['read','commit'],['read','sudo'],['write'],[]]:
            with self.assertRaises(WorkspaceError):
                permissions({'1':invalid})
        for cmd in ('bash -c whoami','ls; uname','../prog','git push','ls | sort','ls >foo'):
            with self.assertRaises(WorkspaceError):
                recipes([cmd])

    def test_file_boundaries(self):
        w=Workspace(self.folder,self.key,dict(self.cfg,**root_info(str(self.root))))
        result=w.execute(1,action('listar'),1,self.stop)
        self.assertIn('fuente.txt',result['output'])
        for hidden in ('.env','externo','link','privado.env','.git'):
            self.assertNotIn(hidden,result['output'])
        for path in ('../secreto','/tmp/file','../file','a//b','foo/../../file','.ENV','foo/.Git/config','a/.sala/db','id_rsa','key.pem'):
            with self.assertRaises(WorkspaceError):
                w.execute(1,action('escribir',ruta=path,contenido='a'),2,self.stop)
        with self.assertRaises(WorkspaceError):
            w.execute(99,action('listar'),2,self.stop)
        with self.assertRaises(WorkspaceError):
            w.execute(1,action('comando',id=20),2,self.stop)
        self.root.rename(self.folder/'old')
        self.root.mkdir()
        with self.assertRaises(WorkspaceError):
            verify_root(w.cfg)

    def test_private_worktrees_and_receipts(self):
        cfg=dict(self.cfg,**root_info(str(self.root)))
        cfg['grants']['2']=list(RIGHTS)
        w=Workspace(self.folder,self.key,cfg)
        edit=action('reemplazar',ruta='fuente.txt',anterior='Hola',nuevo='Cambio')
        self.assertEqual(w.execute(1,edit,1,self.stop),w.execute(1,edit,1,self.stop))
        w.execute(1,action('commit',mensaje='Ajuste'),2,self.stop)
        self.assertIn('Ajuste',w.execute(1,action('historial'),3,self.stop)['output'])
        self.assertIn('+Cambio',w.execute(1,action('diff'),4,self.stop)['output'])
        self.assertIn('Hola',w.execute(2,action('leer',ruta='fuente.txt'),5,self.stop)['output'])
        self.assertNotIn('Ajuste',w.execute(2,action('historial'),6,self.stop)['output'])
        self.assertEqual((self.root/'fuente.txt').read_text(),'Hola\n')
        self.assertFalse(list((self.root/'.git').iterdir()))

    def test_approval_and_conflicts(self):
        steps=iter([req('leer',ruta='fuente.txt'),req('escribir',ruta='fuente.txt',contenido='Saludo'),
                    req('escribir',ruta='src/demo.md',contenido='Informe'),req('commit',mensaje='Entrega'),answer()])
        seen=[]
        def ask(p,m,t,c,stop):
            seen.append(c)
            return next(steps)
        with patch.object(motor,'invoke',ask),Scheduler(self.db) as s:
            cfg=s.configure(self.cfg)
            data=team((0,),workspace=manifest(cfg,[1]))
            s.submit(self.key,motor.Run(data))
            result=done(s,self.key)
            self.assertFalse(result['failed'],result['events'])
            self.assertIn('Hola',seen[1]['resultados'][0]['output'])
            self.assertEqual(result['calls'],5)
            self.assertEqual((self.root/'fuente.txt').read_text(),'Hola\n')
        with Scheduler(self.db) as s:
            with self.assertRaises(WorkspaceError):
                s.changes(dict(self.params,project='otro'),False)
            result=s.changes(self.params,False)
            self.assertIn('Entrega',result['commits'])
            files=result['files']
            self.assertEqual(len(files),2)
            def apply(f):return s.changes(dict(self.params,path=f['path'],token=f['token']),True)
            self.assertTrue(apply(files[1])['applied'])
            self.assertEqual((self.root/'src/demo.md').read_text(),'Informe')
            (self.root/'fuente.txt').write_text('Mi edición')
            with self.assertRaises(WorkspaceError):
                apply(files[0])
            self.assertEqual((self.root/'fuente.txt').read_text(),'Mi edición')
            self.assertEqual([f['status'] for f in s.changes(self.params,False)['files']],['conflict','applied'])
            s.configure(dict(self.cfg,grants={},revision=cfg['revision']))
            with self.assertRaises(WorkspaceError):
                apply(files[1])

    def test_grant_forgery_and_denial(self):
        with patch.object(motor,'invoke',return_value=req('escribir',ruta='a',contenido='b')), Scheduler(self.db) as s:
            cfg=s.configure(dict(self.cfg,grants={'1':['read']}))
            forged=manifest(cfg,[1])
            forged['grants']['1']=['read','write']
            with self.assertRaises(WorkspaceError):
                s.submit(self.key,motor.Run(team((0,),workspace=forged)))
            s.submit(self.key,motor.Run(team((0,),workspace=manifest(cfg,[1]))))
            self.assertTrue(done(s,self.key)['failed'])
            self.assertFalse((self.root/'a').exists())
            key=str(uuid.uuid4())
            s.submit(key,motor.Run(team((0,))))
            self.assertTrue(done(s,key)['failed'])

    def test_review_own_reports_and_corrections(self):
        calls=[]
        def ask(p,m,t,c,stop):
            calls.append(c)
            if c['perfil']['name']=='1':
                if c['fase']=='encargo':
                    return answer(delegar=[dict(id=2,tarea='Editar')])
                if not c['resultados']:
                    return req('leer',ruta='fuente.txt',entrega=2)
                if c['rondas_disponibles']==2:
                    return answer(decision='corregir',corregir=[dict(id=2,tarea='Revisa')])
                return answer(decision='aprobar')
            if not c['resultados']:
                return req('escribir',ruta='fuente.txt',contenido='V2' if c['fase']=='corrección' else 'V1')
            return answer()
        with patch.object(motor,'invoke',ask),Scheduler(self.db) as s:
            cfg=s.configure(dict(self.cfg,grants={'1':['read'],'2':['read','write']}))
            s.submit(self.key,motor.Run(team((0,1),workspace=manifest(cfg,[1,2]))))
            result=done(s,self.key)
            self.assertFalse(result['failed'],result['events'])
            self.assertEqual([e['output'].splitlines()[-1] for e in result['events']
                              if e.get('delivery')==2],['V1','V2'])
            self.assertEqual(s.changes(dict(self.params,agent=2),False)['files'][0]['content'],'V2')
        w=Workspace(self.folder,self.key,cfg)
        with self.assertRaises(WorkspaceError):
            w.execute(1,action('leer',ruta='fuente.txt',entrega=2),1,self.stop,())
        with self.assertRaises(WorkspaceError):
            w.execute(2,action('escribir',ruta='fuente.txt',contenido='X',entrega=1),1,self.stop,[1])

    def test_failed_checks_block_approval(self):
        steps=iter([req('prueba',id=1),answer()])
        with patch.object(motor,'invoke',side_effect=lambda *a:next(steps)), Scheduler(self.db) as s:
            cfg=s.configure(self.cfg)
            with patch('workspaces.run_recipe',return_value=dict(ok=False,code=1,output='Falló')):
                s.submit(self.key,motor.Run(team((0,),workspace=manifest(cfg,[1]))))
                result=done(s,self.key)
                self.assertTrue(result['failed'])
                self.assertIn('pruebas fallidas',result['events'][-1]['body'])

    def test_recover_pending_tool_and_guard_destination(self):
        with Scheduler(self.db) as s:
            cfg=s.configure(self.cfg)
            run=motor.Run(team((0,),workspace=manifest(cfg,[1])))
            s.workspaces.bind(self.key,run)
            run.claim()
            run.finish(1,req('escribir',ruta='dir/a',contenido='hola'),None)
            run.claim()
            s.submit(self.key,run)
        with patch.object(motor,'invoke',return_value=answer()), Scheduler(self.db) as s:
            result=done(s,self.key)
            self.assertEqual(len([e for e in result['events'] if e['kind']=='tool']),1)
            f=s.changes(self.params,False)['files'][0]
            outside=self.folder/'outside'
            outside.mkdir()
            (self.root/'dir').symlink_to(outside,target_is_directory=True)
            with self.assertRaises((OSError,WorkspaceError)):
                s.changes(dict(self.params,path=f['path'],token=f['token']),True)
            self.assertFalse((outside/'a').exists())


if __name__=='__main__':unittest.main()
