"""Carpetas locales y operaciones verificadas por Sala, independientes del proveedor."""
from contextlib import contextmanager
import difflib
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import stat
import subprocess
import tempfile
import threading
import unicodedata

from commands import recipes, run_recipe, WorkspaceError

RIGHTS = ('read', 'write', 'command', 'test', 'git', 'commit')
ACTIONS = {'listar':'read','leer':'read','buscar':'read','escribir':'write','reemplazar':'write',
           'comando':'command','prueba':'test','estado':'git','diff':'git','historial':'git','commit':'commit'}
SKIP = {'node_modules','__pycache__','venv','deriveddata','build','dist','target','vendor',
        'credentials','credentials.json','secrets','secrets.json','id_rsa','id_ed25519','thumbs.db'}
MAX_FILE = 2*1024*1024
MAX_EDIT = 256*1024
GIT_LOCK = threading.Lock()
APPLY_LOCK = threading.Lock()


def check(condition, message):
    if not condition:
        raise WorkspaceError(message)


def project_id(value):
    check(type(value) is str and re.fullmatch('[a-zA-Z0-9_-]{1,90}',value), 'Proyecto no válido.')
    return value


def permissions(grants):
    check(isinstance(grants,dict) and len(grants)<=500, 'Permisos no válidos.')
    for agent, rights in grants.items():
        check(isinstance(agent,str) and re.fullmatch('[1-9][0-9]{0,8}',agent) and
              isinstance(rights,list) and all(x in RIGHTS for x in rights) and
              len(rights)==len(set(rights)) and 'read' in rights, 'Se requiere permiso de lectura.')
        check('commit' not in rights or {'git','write'}<=set(rights),
              'Para crear commits, activa Git y edición.')
    return grants


def root_info(value):
    check(isinstance(value,str) and 0<len(value)<4096 and not any(ord(c)<32 for c in value),
          'Indica la ruta de una carpeta.')
    raw = Path(value).expanduser()
    check(raw.is_absolute(), 'Usa una ruta absoluta o el selector de carpetas.')
    try:
        path = raw.resolve(strict=True)
        s = path.stat()
        check(stat.S_ISDIR(s.st_mode) and os.access(path, os.R_OK|os.X_OK),
              'No se puede leer esta carpeta.')
    except (OSError, RuntimeError):
        raise WorkspaceError('No se encuentra la carpeta o faltan permisos de lectura.')
    home = Path.home().resolve()
    check(len(path.parts)>=3 and path!=home and path not in home.parents and
          not any(p.startswith('.') for p in path.parts[1:]) and
          path not in (Path('/private/tmp'), Path('/private/var'),home/'Library') and
          path.parts[1] not in ('System','usr','Library','bin','sbin','etc','Applications'),
          'Elige una carpeta concreta de proyecto, fuera de las carpetas privadas o de sistema.')
    return dict(root=str(path), identity=[s.st_dev,s.st_ino], git=(path/'.git').exists())


def verify_root(cfg):
    info=root_info(cfg['root'])
    check(info['identity']==cfg['identity'] and info['root']==cfg['root'],
          'La carpeta ha cambiado. Vuelve a vincularla desde Carpeta y permisos.')
    return Path(info['root'])


def allowed(name):
    clean=unicodedata.normalize('NFKC',name).casefold()
    return (bool(clean) and not clean.startswith(('.', '~')) and clean.strip()==clean
            and clean not in SKIP and not any(ord(c)<32 or c in '/\\:' for c in clean)
            and not clean.endswith(('.pem','.p12','.pfx','.key','.kdbx','.keystore','.env','.jks'))
            and not re.search(r'(?:^|[_.-])(secrets?|credentials?|tokens?)(?:[_.-]|$)',clean))


def parts(rel):
    check(type(rel) is str and len(rel)<=600 and all(allowed(x) for x in rel.split('/')),
          'Ruta fuera del proyecto o archivo protegido.')
    return rel.split('/')


@contextmanager
def directory(root, elements=(), create=False, identity=None):
    """Abrir desde un descriptor en cada nivel. No seguir enlaces, ni al aplicar cambios."""
    flags=os.O_RDONLY|os.O_DIRECTORY|os.O_NOFOLLOW
    fd=os.open(root,flags)
    try:
        s=os.fstat(fd)
        if identity:
            check(identity==[s.st_dev,s.st_ino], 'La carpeta de trabajo cambió.')
        for name in elements:
            if create:
                try:
                    os.mkdir(name,dir_fd=fd)
                except FileExistsError:
                    pass
            new=os.open(name,flags,dir_fd=fd)
            os.close(fd)
            fd=new
        yield fd
    finally:
        os.close(fd)


def read_at(fd,name,limit=MAX_FILE):
    with os.fdopen(os.open(name,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK,dir_fd=fd),'rb') as f:
        info=os.fstat(f.fileno())
        check(stat.S_ISREG(info.st_mode) and info.st_nlink==1 and info.st_size<=limit,
              'Solo se admiten archivos normales sin enlaces y dentro del límite de tamaño.')
        raw=f.read(limit+1)
        check(len(raw)<=limit,'Archivo demasiado grande.')
        return raw,stat.S_IMODE(info.st_mode)&0o777


def read_text(root,rel,optional=False):
    items=parts(rel)
    try:
        with directory(root,items[:-1]) as fd:
            raw,_=read_at(fd,items[-1])
    except FileNotFoundError:
        if optional:
            return None
        raise WorkspaceError('No existe el archivo en la copia.')
    return decode_text(raw)


def decode_text(raw):
    try:
        check(b'\0' not in raw, 'El archivo no es de texto.')
        return raw.decode('utf-8')
    except UnicodeError:
        raise WorkspaceError('Solo se puede editar texto UTF-8.')


def replace_file(root,rel,value,original,identity=None):
    items=parts(rel)
    name=items[-1]
    with directory(root,items[:-1],create=True,identity=identity) as fd:
        try:
            raw,mode=read_at(fd,name)
            previous=decode_text(raw)
        except FileNotFoundError:
            previous,mode=None,0o644
        if previous==value:
            return
        check(previous==original,'Conflicto. El original cambió desde el inicio. Descarga el parche para integrarlo.')
        tmp='.sala-'+secrets.token_hex(16)
        with os.fdopen(os.open(tmp,os.O_CREAT|os.O_WRONLY|os.O_EXCL,0o600,dir_fd=fd),'wb') as out:
            out.write(value.encode('utf8'))
            os.fchmod(out.fileno(),mode)
            out.flush()
            os.fsync(out.fileno())
        try:
            if previous is None:
                os.link(tmp,name,src_dir_fd=fd,dst_dir_fd=fd,follow_symlinks=False)
            else:
                check(read_at(fd,name)[0]==raw,'El archivo ha cambiado mientras se aplicaba la entrega.')
                os.replace(tmp,name,src_dir_fd=fd,dst_dir_fd=fd)
        finally:
            try:
                os.unlink(tmp,dir_fd=fd)
            except FileNotFoundError:
                pass


def snapshot(cfg,dest,stop):
    root=verify_root(cfg)
    total=count=0
    with directory(root,identity=cfg['identity']) as source:
        for location,dirs,files,fd in os.fwalk('.',dir_fd=source,follow_symlinks=False):
            check(not stop.is_set(),'Copia interrumpida.')
            dirs[:]=[d for d in dirs if allowed(d) and
                     stat.S_ISDIR(os.stat(d,dir_fd=fd,follow_symlinks=False).st_mode)]
            for name in files:
                if not allowed(name):
                    continue
                info=os.stat(name,dir_fd=fd,follow_symlinks=False)
                if info.st_nlink!=1 or not stat.S_ISREG(info.st_mode) or info.st_size>MAX_FILE:
                    continue
                raw,mode=read_at(fd,name)
                total+=len(raw)
                count+=1
                check(count<=12000 and total<=128*1024*1024,
                      'La carpeta supera 12 000 archivos o 128 MiB. Selecciona una subcarpeta.')
                target=dest/location/name
                target.parent.mkdir(parents=True,exist_ok=True)
                target.write_bytes(raw)
                target.chmod(0o755 if mode&0o111 else 0o644)


def git(tree,*args,raw=False):
    # Repositorio privado, sin configuración de usuario, remotos ni hooks del proyecto.
    env=dict(PATH='/usr/bin:/bin',HOME='/var/empty',LANG='en_US.UTF-8',GIT_CONFIG_NOSYSTEM='1',
             GIT_CONFIG_GLOBAL='/dev/null',GIT_TERMINAL_PROMPT='0',GIT_ALLOW_PROTOCOL='',
             GIT_LITERAL_PATHSPECS='1',GIT_CEILING_DIRECTORIES=str(tree.parent))
    cmd=['/usr/bin/git','--no-pager','-c','core.hooksPath=/dev/null','-c','core.fsmonitor=false',
         '-c','user.name=Sala','-c','user.email=sala@localhost','-c','commit.gpgSign=false',*args]
    proc=subprocess.run(cmd,cwd=tree,env=env,stdin=subprocess.DEVNULL,
                        stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,timeout=60)
    check(proc.returncode==0,'No se pudo completar la operación de Git en la copia local.')
    return proc.stdout if raw else proc.stdout[:16000].decode(errors='replace').strip()


def init_tree(folder,tree,with_git):
    base=folder/'base'
    if with_git:
        with GIT_LOCK:
            repo=folder/'repo'
            if not repo.exists():
                with tempfile.TemporaryDirectory(dir=folder) as stage:
                    private=Path(stage)/'repo'
                    shutil.copytree(base,private)
                    git(private,'init','--template=','-b','base')
                    git(private,'add','-A')
                    git(private,'commit','--allow-empty','-m','Inicio del encargo')
                    private.rename(repo)
            # Si se cerró durante el alta, Git puede haber dejado un registro incompleto.
            if not tree.exists():
                git(repo,'worktree','prune','--expire=now')
                git(repo,'worktree','add','-B',tree.name,str(tree),'base')
    else:
        with tempfile.TemporaryDirectory(dir=folder) as stage:
            tmp=Path(stage)/'files'
            shutil.copytree(base,tmp)
            tmp.rename(tree)


def files_in(tree):
    for location,dirs,files in os.walk(tree):
        dirs[:]=sorted(d for d in dirs if allowed(d))
        for name in sorted(files):
            if allowed(name):
                yield (Path(location)/name).relative_to(tree).as_posix()


def authorize(action,rights):
    check(isinstance(action,dict) and type(action.get('tipo')) is str and
          ACTIONS.get(action['tipo']) in rights, 'Acción bloqueada por los permisos de este agente.')
    kind=action['tipo']
    fields={'leer':{'ruta','desde'},'escribir':{'ruta','contenido'},
            'reemplazar':{'ruta','anterior','nuevo'},'listar':{'ruta','desde'},
            'buscar':{'texto'},'comando':{'id'},'prueba':{'id'},'commit':{'mensaje'}}
    if kind in ('leer','listar','buscar','prueba'):
        fields[kind].add('entrega')
    check(not set(action)-{'tipo'}-fields.get(kind,set()),'Argumentos de herramienta no autorizados.')
    return kind


def tool_text(value,limit,empty=False):
    check(isinstance(value,str) and (empty or value.strip()) and len(value)<=limit and '\0' not in value,
          'El texto de la operación no es válido.')
    return value


class Workspace:
    """Una instantánea de origen por encargo. Una copia persistente por agente."""
    def __init__(self, base, key, config):
        check(re.fullmatch('[a-f0-9-]{36}',key),'Identificador de encargo no válido.')
        self.folder=base/key
        self.cfg=config
        self.init_lock=threading.Lock()
        self.users=0
        self.retired=False
        self.cv=threading.Condition()

    def tree(self,i):
        check(type(i) is int and i>0,'Agente no válido.')
        return self.folder/('agente-'+str(i))

    def job(self,i,action,sequence,stop,reviewable):
        with self.cv:
            check(not self.retired,'Encargo cerrado.')
            self.users+=1
        try:
            result=self.execute(i,action,sequence,stop,reviewable)
            # Guardar solo la entrega y su referencia inicial, nunca el proyecto completo.
            if result['action'] in ('escribir','reemplazar'):
                path=result['path']
                result['_artifact']=(i,path,read_text(self.folder/'base',path,True),
                                     read_text(self.tree(i),path))
            elif result['action']=='commit':
                patch=git(self.tree(i),'format-patch','--stdout','base..HEAD',raw=True)
                result['_artifact']=(i,'',None,patch.decode('utf8',errors='replace'))
            return result
        finally:
            with self.cv:
                self.users-=1
                self.cv.notify_all()

    def retire(self):
        def clean():
            with self.cv:
                self.cv.wait_for(lambda:self.users==0)
            shutil.rmtree(self.folder,ignore_errors=True)
        with self.cv:
            self.retired=True
        threading.Thread(target=clean,daemon=True).start()

    def prepare(self,i,stop):
        verify_root(self.cfg)
        with self.init_lock:
            self.folder.mkdir(parents=True,exist_ok=True,mode=0o700)
            base=self.folder/'base'
            if not base.exists():
                with tempfile.TemporaryDirectory(dir=self.folder) as stage:
                    tmp=Path(stage)/'base'
                    tmp.mkdir()
                    snapshot(self.cfg,tmp,stop)
                    tmp.rename(base)
            tree=self.tree(i)
            if not tree.exists():
                init_tree(self.folder,tree,'git' in self.cfg['grants'][str(i)])
        return tree

    def execute(self,i,action,sequence,stop,reviewable=()):
        rights=self.cfg['grants'].get(str(i),[])
        kind=authorize(action,rights)
        if 'entrega' in action:
            target=action['entrega']
            check(type(target) is int and target in reviewable and
                  'write' in self.cfg['grants'].get(str(target),[]),
                  'Solo se pueden comprobar entregas directas durante su revisión.')
            tree=self.tree(target)
            check(tree.is_dir(),'La copia de la entrega no está disponible.')
        else:
            tree=self.prepare(i,stop)
        receipt=self.folder/('paso-%d.json'%sequence)
        if receipt.is_file():
            return json.loads(receipt.read_text())
        check(not stop.is_set(),'Operación interrumpida.')
        result=self.perform(tree,kind,action,stop,sequence)
        if 'entrega' in action:
            result['delivery']=action['entrega']
        tmp=receipt.with_suffix('.tmp')
        tmp.write_text(json.dumps(result))
        tmp.replace(receipt)
        return result

    def perform(self,tree,kind,a,stop,sequence):
        route=a.get('ruta','')
        start=a.get('desde',1)
        check(type(start) is int and start>0,'Posición no válida.')
        result=dict(ok=True,action=kind)
        if kind in ('leer','listar','escribir','reemplazar'):
            if kind!='listar' or route!='':
                parts(route)
            result['path']=route
        if kind=='listar':
            names=[n for n in files_in(tree) if not route or n.startswith(route+'/')]
            out='\n'.join(names[start-1:start+199])
            out=f'{len(names)} archivos. Desde {start}.\n'+out
        elif kind=='buscar':
            text=tool_text(a.get('texto'),200)
            matches=[]
            for name in files_in(tree):
                try:
                    lines=read_text(tree,name).splitlines()
                except WorkspaceError:
                    continue
                for n,line in enumerate(lines,1):
                    if text in line:
                        matches.append(f'{name}:{n} {line[:240]}')
                    if len(matches)>=50:break
                if len(matches)>=50 or stop.is_set():break
            out='\n'.join(matches) or 'Sin coincidencias.'
        elif kind=='leer':
            source=read_text(tree,route)
            out=f'{len(source)} caracteres. Desde {start}.\n'+source[start-1:start+11999]
        elif kind in ('escribir','reemplazar'):
            previous=read_text(tree,route,optional=True)
            # Guardar la intención antes de sustituir el archivo. Una interrupción entre
            # la escritura y el recibo no debe aplicar dos veces el mismo reemplazo.
            intent=self.folder/('edicion-%d.json'%sequence)
            if intent.is_file():
                record=json.loads(intent.read_text())
                value,previous=record['new'],record['old']
            elif kind=='escribir':
                value=tool_text(a.get('contenido'),MAX_EDIT,True)
            else:
                before=tool_text(a.get('anterior'),MAX_EDIT)
                after=tool_text(a.get('nuevo'),MAX_EDIT,True)
                check(previous is not None and previous.count(before)==1,
                      'El fragmento debe aparecer exactamente una vez.')
                value=previous.replace(before,after,1)
            check(len(value.encode())<=MAX_EDIT and len((previous or '').encode())<=MAX_EDIT,
                  'La edición supera 256 KiB.')
            if not intent.exists():
                tmp=intent.with_suffix('.tmp')
                tmp.write_text(json.dumps(dict(old=previous,new=value)))
                tmp.replace(intent)
            replace_file(tree,route,value,previous)
            out='Guardado en la copia del agente. Pendiente de integración.'
        elif kind in ('comando','prueba'):
            options=self.cfg['commands' if kind=='comando' else 'tests']
            choice=a.get('id')
            check(type(choice) is int and 1<=choice<=len(options),'Instrucción no autorizada.')
            line=options[choice-1]
            result.update(recipe=line, **run_recipe(tree,line,stop))
            return result
        elif kind=='estado':
            out=git(tree,'status','--short','--branch')
        elif kind=='historial':
            out=git(tree,'log','--oneline','-15')
        elif kind=='diff':
            out=git(tree,'diff','--no-ext-diff','--no-textconv','base','--') or 'Sin cambios en archivos registrados.'
        elif kind=='commit':
            message=tool_text(a.get('mensaje'),240)
            marker='Sala-Paso: '+str(sequence)
            check('Sala-Paso:' not in message and '\n' not in message and '\r' not in message,
                  'Usa un mensaje de commit de una sola línea.')
            if marker not in git(tree,'log','-1','--format=%B').splitlines():
                check(git(tree,'status','--porcelain'),'No hay cambios para el commit.')
                git(tree,'add','-A')
                git(tree,'commit','-m',message,'-m',marker)
            out=git(tree,'log','--oneline','-1')
            result['commit']=git(tree,'rev-parse','HEAD')
        else:
            raise WorkspaceError('Operación no disponible.')
        result['output']=out[:14000]
        if len(out)>14000:
            result['output']+='\n… resultado recortado'
        return result


def patch_text(name,old,new):
    lines=difflib.unified_diff((old or '').splitlines(True),new.splitlines(True),
                               'a/'+name if old is not None else '/dev/null','b/'+name)
    return ''.join(line if line.endswith('\n') else line+'\n\\ No newline at end of file\n' for line in lines)


def describe(action):
    if not isinstance(action,dict):
        return 'Solicitud de herramienta'
    return ' · '.join(str(action[k])[:160] for k in ('tipo','ruta','id') if k in action)


def manifest(config,ids):
    grants={str(i):config['grants'][str(i)] for i in ids if str(i) in config['grants']}
    return dict(revision=config['revision'],grants=grants,commands=config['commands'],tests=config['tests'])


class WorkspaceStore:
    """Toda decisión de acceso se contrasta con la configuración del proyecto en SQLite."""
    def __init__(self,db,folder):
        self.db=db
        self.folder=folder
        with db:
            db.executescript('''
                CREATE TABLE IF NOT EXISTS workspaces (
                    project TEXT PRIMARY KEY, config TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS work_orders (
                    run TEXT PRIMARY KEY, project TEXT NOT NULL, config TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS artifacts (
                    run TEXT NOT NULL, agent INTEGER NOT NULL, path TEXT NOT NULL,
                    original TEXT, content TEXT NOT NULL, PRIMARY KEY(run,agent,path));
            ''')

    def get(self,project):
        row=self.db.execute('SELECT config FROM workspaces WHERE project=?',(project_id(project),)).fetchone()
        return json.loads(row[0]) if row else dict(root='',revision='',grants={},commands=[],tests=[])

    def set(self,project,data):
        old=self.get(project)
        check(data.get('revision','')==old['revision'],'La configuración cambió. Vuelve a abrir la carpeta.')
        if data.get('root')=='':
            cfg=dict(root='',grants={},commands=[],tests=[])
        else:
            cfg=root_info(data.get('root'))
            cfg.update(grants=permissions(data.get('grants')),commands=recipes(data.get('commands')),
                       tests=recipes(data.get('tests')))
            for rights in cfg['grants'].values():
                check('command' not in rights or cfg['commands'],'Añade un comando autorizado.')
                check('test' not in rights or cfg['tests'],'Añade una orden de prueba.')
        cfg['revision']=secrets.token_hex(16)
        with self.db:
            self.db.execute('INSERT OR REPLACE INTO workspaces VALUES (?,?)',(project,json.dumps(cfg)))
        return cfg

    def bind(self,key,run):
        requested=run.data.get('workspace')
        if not requested:
            return
        cfg=self.get(run.data.get('projectKey'))
        check(cfg['root'] and requested==manifest(cfg,run.flow.actors if run.flow else run.team),
              'Los permisos o la carpeta han cambiado. Vuelve a abrir Carpeta y permisos.')
        cfg['grants']=requested['grants']
        run.workspace=Workspace(self.folder,key,cfg)

    def register(self,key,run):
        if run.workspace:
            self.db.execute('INSERT INTO work_orders VALUES (?,?,?)',
                            (key,run.data['projectKey'],json.dumps(run.workspace.cfg)))

    def delivery(self,data):
        project=project_id(data['project'])
        key=data['key']
        agent=data['agent']
        check(type(agent) is int and agent>0,'Agente no válido.')
        row=self.db.execute('''SELECT config,summary FROM work_orders w JOIN runs r ON w.run=r.key
                               WHERE project=? AND run=?''',(project,key)).fetchone()
        check(row,'Entrega no disponible en este proyecto.')
        cfg,summary=map(json.loads,row)
        check(summary['done'],'Espera a que termine el encargo para integrar los cambios.')
        rights=cfg['grants'].get(str(agent),[])
        check('write' in rights,'El agente no puede entregar cambios.')
        current=self.get(project)
        artifacts=self.db.execute(
            'SELECT path,original,content FROM artifacts WHERE run=? AND agent=? ORDER BY path',
            (key,agent)).fetchall()
        permitted=(current.get('identity')==cfg['identity'] and current['root']==cfg['root']
                   and 'write' in current['grants'].get(str(agent),[]))
        return cfg,artifacts,permitted


def review_changes(order,data,apply=False):
    cfg,artifacts,permitted=order
    files=[]
    bundle=''
    try:
        target=verify_root(cfg) if permitted else None
    except WorkspaceError:
        target=None
    if apply:
        check(target is not None and data.get('path'),'Esta entrega no tiene permiso de integración.')
    for path,old,new in artifacts:
        if not path:
            bundle=new
            continue
        if apply and path!=data['path']:
            continue
        if old==new:
            continue
        token=hashlib.sha256(json.dumps([path,old,new]).encode()).hexdigest()
        if apply:
            check(token==data.get('token'),'Ha cambiado la entrega. Revísala de nuevo.')
            with APPLY_LOCK:
                replace_file(target,path,new,old,cfg['identity'])
            return {'applied':True}
        status='denied'
        if target:
            try:
                now=read_text(target,path,True)
                status='applied' if now==new else 'pending' if now==old else 'conflict'
            except (WorkspaceError,OSError):
                status='conflict'
        files.append(dict(path=path,status=status,token=token,new=old is None,
                          patch=patch_text(path,old,new),content=new))
    check(not apply,'La entrega ya no contiene cambios.')
    return dict(files=files,commits=bundle,root=cfg['root'])
