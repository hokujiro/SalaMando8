"""Render de scripts de proyecto en un proceso restringido y desechable de Blender."""
PROFILE=r'''
(version 1)
(deny default)
(import "dyld-support.sb")
(import "system.sb")
(system-graphics)
(allow process-exec (literal "/Applications/Blender.app/Contents/MacOS/Blender"))
(allow sysctl-read)
(allow file-read-metadata)
(allow file-read* file-map-executable
 (subpath "/Applications/Blender.app")
 (subpath "/System/Library") (subpath "/usr/lib") (subpath "/usr/share")
 (subpath "/Library/Apple") (subpath "/Library/Fonts") (subpath "/private/var/db/dyld")
 (literal "/dev/null") (literal "/dev/random") (literal "/dev/urandom")
 (literal "/private/etc/localtime"))
(allow file-write* (literal "/dev/null"))
(allow file-read* file-write* (subpath (param "STAGE")))
(deny network*)
'''

import ast
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time
from cine import BLENDER, FilmError, require

LOCK=threading.Semaphore(2)
SANDBOX='/usr/bin/sandbox-exec'
MODULES={'bpy','bmesh','math','mathutils','random','itertools','colorsys','statistics'}
FORBIDDEN={'open','eval','exec','globals','locals','compile','getattr','setattr','delattr','vars','input','breakpoint',
           'handlers','drivers','driver_add','driver_namespace','libraries','texts','preferences','wm','script','python',
           'load','save','save_render','write','render_write','addons','as_pointer','bl_rna','rna_type','system','path'}
def validate(code):
    require(type(code) is str and 0<len(code.strip())<=26000,'Usa entre 1 y 26000 caracteres de Python.')
    try:tree=ast.parse(code)
    except (SyntaxError,ValueError,RecursionError) as exc:raise FilmError(str(exc)) from None
    for node in ast.walk(tree):
        if isinstance(node,(ast.Import,ast.ImportFrom)):
            paths=[node.module] if isinstance(node,ast.ImportFrom) else [n.name for n in node.names]
            require(not getattr(node,'level',0) and all(n in MODULES for n in paths),'Importación no autorizada. Usa bpy, bmesh, math, mathutils o random.')
        for name in (getattr(node,'attr',''),getattr(node,'id',''),getattr(node,'name','')):
            require(not name.startswith('__') and name not in FORBIDDEN,'Operación no admitida en el taller de Blender: '+name)
    return code

def ready():
    return sys.platform=='darwin' and all(os.access(p,os.X_OK) for p in (BLENDER,SANDBOX))

def isolated(stage,stop,timeout,progress):
    # La política del sistema operativo es la frontera. El AST solo detecta errores frecuentes.
    require(ready(),'No está disponible el aislamiento de Blender en este Mac.')
    for d in ('tmp','home','salida'):(stage/d).mkdir()
    shutil.copyfile(Path(__file__).with_name('escena.py'),stage/'escena.py')
    env=dict(PATH='/usr/bin:/bin',HOME=str(stage/'home'),TMPDIR=str(stage/'tmp'),LANG='en_US.UTF-8',PYTHONNOUSERSITE='1')
    wrapper=('import os,resource,sys; resource.setrlimit(resource.RLIMIT_FSIZE,(134217728,134217728)); '
             'resource.setrlimit(resource.RLIMIT_CPU,('+str(timeout*4)+','+str(timeout*4+10)+')); os.execv(sys.argv[1],sys.argv[1:])')
    cmd=[sys.executable,'-I','-S','-c',wrapper,SANDBOX,'-D','STAGE='+str(stage),'-p',PROFILE,
         BLENDER,'-b','--factory-startup','--disable-autoexec','--python-exit-code','12','-t','4','--python',str(stage/'escena.py')]
    with tempfile.TemporaryFile() as output:
        proc=subprocess.Popen(cmd,cwd=stage,env=env,stdin=subprocess.DEVNULL,stdout=output,stderr=subprocess.STDOUT,start_new_session=True)
        end=time.monotonic()+timeout
        try:
            while proc.poll() is None:
                if stop.wait(.15):raise FilmError('Render cancelado.')
                if time.monotonic()>end or output.tell()>8_000_000:raise FilmError('Se alcanzó el límite de tiempo o salida de Blender.')
                if progress:progress()
                if shutil.disk_usage(stage).free<400_000_000:raise FilmError('Espacio insuficiente para el render.')
        finally:
            if proc.poll() is None:
                try:os.killpg(proc.pid,signal.SIGKILL)
                except ProcessLookupError:pass
                proc.wait()
        if proc.returncode:
            output.seek(0)
            msg=output.read()[-2000:].decode(errors='replace').replace(str(stage),'<taller>')
            raise FilmError('Blender no pudo generar la escena. '+msg)

def inventory(path):
    """Datos escritos por el módulo del agente. Se acotan antes de volver a un prompt."""
    try:
        require(path.is_file() and not path.is_symlink() and path.stat().st_size<=200000)
        rows=[]
        for r in json.loads(path.read_text())[:80]:
            name,kind=r['nombre'],r['tipo']
            require(type(name) is str and name.isprintable() and type(kind) is str and kind.isalpha())
            spots=[[float(v) for v in r[k]] for k in ('pos','dim')]
            require(all(len(v)==3 and all(abs(n)<1e6 for n in v) for v in spots))
            rows.append(dict(nombre=name[:60],tipo=kind[:16],pos=spots[0],dim=spots[1]))
        return rows
    except (OSError,ValueError,KeyError,TypeError):
        return []

def generate(scripts,opts,stop,dest,mode='preview',frames=None,progress=None):
    require(scripts and mode in ('preview','pilot','final'))
    data=dict(modules=[validate(s) for s in scripts],opts=opts,mode=mode,frames=frames)
    while not LOCK.acquire(timeout=.15):
        if stop.is_set():raise FilmError('Render cancelado.')
    try:
        with tempfile.TemporaryDirectory(prefix='sala-blender-') as name:
            stage=Path(name).resolve()
            (stage/'escena.json').write_text(json.dumps(data))
            out=stage/'salida'
            def report():
                if progress and out.is_dir() and not out.is_symlink():progress(len(list(out.glob('*.jpg'))))
            if stop.is_set():raise FilmError('Render cancelado.')
            isolated(stage,stop,120 if mode=='preview' else 7200,report if progress else None)
            require(out.is_dir() and not out.is_symlink(),'Carpeta de render no válida.')
            count=len(frames) if mode=='preview' else 24*(min(12,opts['seconds']) if mode=='pilot' else opts['seconds'])
            for n in range(1,count+2):
                key=('%05d.jpg'%n) if n<=count else 'escenas.blend'
                f=out/key
                require(not f.is_symlink() and f.is_file() and f.stat().st_nlink==1 and 0<f.stat().st_size<=134217728,'Falta una salida válida de Blender.')
                if n<=count:
                    with f.open('rb') as handle:require(handle.read(3)==b'\xff\xd8\xff','Vista inválida de Blender.')
                shutil.copyfile(f,dest/key)
            return inventory(out/'inventario.json')
    finally:
        LOCK.release()

def name(step,attempt):
    require(re.fullmatch(r's[1-9][0-9]?',step) and type(attempt) is int and 1<=attempt<=99)
    return 'bpy-'+step+'-'+str(attempt)

def preview(folder,step,attempt,base,code,frames,opts,stop):
    prefix=name(step,attempt)
    end=24*opts['seconds']
    if not frames:frames=[1,(end+1)//2,end]
    require(type(frames) is list and 1<=len(frames)<=4 and all(type(n) is int and 1<=n<=end for n in frames),'Elige de uno a cuatro fotogramas válidos.')
    with tempfile.TemporaryDirectory(dir=folder) as temp:
        dest=Path(temp)
        objects=generate([*base,code],opts,stop,dest,frames=frames)
        files=[]
        for i in range(len(frames)):
            f=prefix+'-'+str(i+1)+'.jpg'
            (dest/('%05d.jpg'%(i+1))).replace(folder/f)
            files.append(f)
        (dest/'escenas.blend').replace(folder/(prefix+'.blend'))
        (dest/(prefix+'.py')).write_text(code)
        (dest/(prefix+'.py')).replace(folder/(prefix+'.py'))
    return dict(previews=files,frames=frames,script=prefix+'.py',scene=prefix+'.blend',objects=objects)

