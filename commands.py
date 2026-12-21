"""Recetas locales elegidas por la dirección, en una copia de un solo uso."""
import os
from pathlib import Path
import re
import shlex
import shutil
import signal
import subprocess
import sys
import tempfile
import time


class WorkspaceError(ValueError):
    pass


SEARCH = '/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin:/Library/Developer/CommandLineTools/usr/bin'
SANDBOX = '/usr/bin/sandbox-exec'
# Sin red, servicios de usuario, directorios personales ni acceso al servidor de Sala.
PROFILE = r'''
(version 1)
(deny default)
(import "dyld-support.sb")
(allow process-fork process-exec)
(allow sysctl-read)
(allow file-read-metadata)
(allow file-read-data (literal "/opt/homebrew/etc/openssl@3/openssl.cnf")
                      (literal "/usr/local/etc/openssl@3/openssl.cnf"))
(allow file-read* file-map-executable
    (subpath "/System/Library") (subpath "/usr/lib") (subpath "/usr/share")
    (subpath "/Library/Apple") (subpath "/Library/Developer/CommandLineTools")
    (subpath "/Applications/Xcode.app/Contents/Developer")
    (subpath "/usr/bin") (subpath "/bin") (subpath "/usr/libexec")
    (subpath "/opt/homebrew/bin") (subpath "/opt/homebrew/Cellar")
    (subpath "/opt/homebrew/opt") (subpath "/opt/homebrew/lib")
    (subpath "/usr/local/bin") (subpath "/usr/local/lib")
    (subpath "/private/var/db/dyld")
    (literal "/dev/null") (literal "/dev/random") (literal "/dev/urandom")
    (literal "/private/etc/localtime"))
(allow file-write* (literal "/dev/null"))
(allow file-read* file-write* file-map-executable (subpath (param "STAGE")))
(deny network*)
'''


def recipes(lines):
    if not isinstance(lines, list) or len(lines)>10:
        raise WorkspaceError('Define hasta diez instrucciones de cada tipo.')
    for line in lines:
        if not isinstance(line, str) or not 1<=len(line)<=400 or any(ord(c)<32 for c in line):
            raise WorkspaceError('Cada instrucción debe ocupar una línea de hasta 400 caracteres.')
        try:
            args = shlex.split(line)
        except ValueError:
            raise WorkspaceError('Comprueba las comillas de las instrucciones.')
        if (not args or not re.fullmatch(r'[a-zA-Z0-9][a-zA-Z0-9+_.-]*', args[0])
                or args[0] in ('git','sh','bash','zsh','env','sudo','osascript','open','ssh')
                or any(c in line for c in '|;&<>$`')):
            raise WorkspaceError('Usa un programa y argumentos, sin shell, rutas de ejecutable ni operadores.')
    return lines


def run_recipe(tree, line, stop, timeout=90):
    if sys.platform != 'darwin' or not Path(SANDBOX).is_file():
        raise WorkspaceError('No está disponible el aislamiento de macOS. No se ejecutó el programa.')
    args = shlex.split(recipes([line])[0])
    binary = shutil.which(args[0], path=SEARCH)
    if not binary:
        raise WorkspaceError('No se encuentra el programa autorizado en este Mac.')
    with tempfile.TemporaryDirectory(prefix='sala-test-') as name:
        stage = Path(name).resolve()
        target = stage/'proyecto'
        shutil.copytree(tree, target, ignore=shutil.ignore_patterns('.git'), symlinks=True)
        for folder in ('tmp','home'):
            (stage/folder).mkdir()
        env = dict(PATH=SEARCH, HOME=str(stage/'home'), TMPDIR=str(stage/'tmp'),
                   LANG='en_US.UTF-8', CI='true', NO_COLOR='1', PYTHONDONTWRITEBYTECODE='1',
                   PYTHONNOUSERSITE='1', npm_config_offline='true', npm_config_audit='false')
        # Limitar el proceso sin preexec_fn en un servidor con varios hilos.
        wrapper = ('import os,resource,sys; '
                   'resource.setrlimit(resource.RLIMIT_FSIZE,(33554432,33554432)); '
                   'resource.setrlimit(resource.RLIMIT_CPU,(75,80)); '
                   'os.execv(sys.argv[1],sys.argv[1:])')
        cmd = [sys.executable,'-I','-S','-c',wrapper,SANDBOX,'-D','STAGE='+str(stage),
               '-p',PROFILE,binary,*args[1:]]
        if stop.is_set():
            raise WorkspaceError('Acción interrumpida.')
        with tempfile.TemporaryFile() as output:
            proc = subprocess.Popen(cmd, cwd=target, env=env, stdin=subprocess.DEVNULL,
                                    stdout=output, stderr=subprocess.STDOUT, start_new_session=True)
            deadline = time.monotonic()+timeout
            try:
                while proc.poll() is None:
                    if stop.wait(.1):
                        raise WorkspaceError('Acción interrumpida.')
                    if time.monotonic()>=deadline or os.fstat(output.fileno()).st_size>2_000_000:
                        raise WorkspaceError('Se alcanzó el límite de tiempo o salida del programa.')
            finally:
                try:
                    os.killpg(proc.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                proc.wait()
            output.seek(0)
            raw = output.read(12001).decode(errors='replace')
            if raw.startswith('sandbox-exec:'):
                raise WorkspaceError('macOS no pudo aislar el programa. No se ejecutó fuera del aislamiento.')
            text = raw[:12000].replace(str(stage),'<copia>')
            return dict(ok=proc.returncode==0, code=proc.returncode,
                        output=text+('\n… salida recortada' if len(raw)>12000 else ''))
