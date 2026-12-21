"""Adaptadores de las CLI locales. Nunca reenviar al navegador credenciales ni stderr."""
import json
import os
from pathlib import Path
import re
import shutil
import signal
import subprocess
import tempfile
import time

NAMES = {'codex': 'Codex', 'claude': 'Claude Code', 'gemini': 'Gemini'}
PATH = os.pathsep.join(d for d in os.get_exec_path() if os.path.isabs(d))
BUNDLED = '/Applications/ChatGPT.app/Contents/Resources/codex-cli/bin/codex'
CLAUDE = ['-p', '--safe-mode', '--setting-sources', '', '--settings',
          '{"disableAllHooks":true}', '--tools', '', '--disallowedTools', '*',
          '--strict-mcp-config', '--disable-slash-commands', '--max-turns', '1',
          '--no-session-persistence', '--output-format', 'json']
CODEX = ['exec', '--ephemeral', '--json', '--ignore-user-config', '--ignore-rules',
         '--skip-git-repo-check', '--sandbox', 'read-only', '-c', 'approval_policy="never"',
         '-c', 'web_search="disabled"', '-c', 'project_doc_max_bytes=0',
         '--disable', 'apps', '--disable', 'hooks', '--disable', 'multi_agent',
         '--disable', 'shell_tool', '--disable', 'memories']
# Solo para que la dirección creativa localice ejemplos públicos. Sin archivos, comandos ni MCP.
CLAUDE_WEB = ['-p', '--safe-mode', '--setting-sources', '', '--settings',
              '{"disableAllHooks":true}', '--tools', 'WebSearch', '--allowedTools', 'WebSearch',
              '--strict-mcp-config', '--disable-slash-commands', '--max-turns', '8',
              '--no-session-persistence', '--output-format', 'json']
MODEL = re.compile(r'[A-Za-z0-9][A-Za-z0-9._:-]{0,89}')


def cli(key):
    found = shutil.which(key, path=PATH) if key in NAMES else None
    # La CLI de la aplicación usa el mismo catálogo de modelos que la cuenta de escritorio.
    if key == 'codex' and found in (None, '/opt/homebrew/bin/codex', '/usr/local/bin/codex'):
        return shutil.which(BUNDLED) or found
    return found


def environment():
    return dict(HOME=str(Path.home()), PATH='/usr/bin:/bin:/opt/homebrew/bin:/usr/local/bin',
                LANG='en_US.UTF-8', DISABLE_AUTOUPDATER='1', DISABLE_TELEMETRY='1',
                DISABLE_ERROR_REPORTING='1', CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC='1',
                CLAUDE_CODE_DISABLE_AUTO_MEMORY='1', CLAUDE_CODE_MAX_RETRIES='0')


def connections():
    result = {}
    for key in NAMES:
        path = cli(key)
        status = 'Sin instalar' if not path else 'Sesión sin verificar'
        if path:
            try:
                if key == 'gemini':
                    if (Path.home()/'.gemini/oauth_creds.json').is_file():
                        status = 'Acceso local detectado'
                    else:
                        status = 'Por verificar en Gemini'
                else:
                    flags = ['login', 'status'] if key == 'codex' else ['auth', 'status', '--json']
                    with tempfile.TemporaryDirectory() as cwd:
                        check = subprocess.run([path, *flags], stdin=subprocess.DEVNULL,
                                               stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                               cwd=cwd, env=environment(), timeout=6)
                    ok = check.returncode == 0
                    if key == 'claude':
                        ok = json.loads(check.stdout).get('loggedIn') is True
                    status = 'Sesión iniciada' if ok else 'Sin sesión'
            except (OSError, ValueError, subprocess.TimeoutExpired, AttributeError):
                pass
        result[key] = {'installed': bool(path), 'status': status}
    return result


def metrics(key, obj):
    """Conservar el contador histórico y el desglose de facturación por modelo."""
    def n(d, k):
        v = d.get(k, 0)
        return v if type(v) is int and 0 <= v < 10**10 else 0
    parts=[]
    if key == 'gemini':
        for name,model in obj.get('stats', {}).get('models', {}).items():
            t = model.get('tokens', {})
            i = n(t, 'prompt') or n(t, 'input') + n(t, 'cached')
            o = n(t, 'candidates')
            total = n(t, 'total') or i + o + n(t, 'thoughts')
            if total:
                parts.append(dict(model=name,input=i,output=o,total=total,cached=min(i,n(t,'cached')),
                                  reasoning=n(t,'thoughts') or max(0,total-i-o)))
    else:
        t = obj.get('usage') or {}
        inp, out = n(t, 'input_tokens'), n(t, 'output_tokens')
        model=obj.get('model','')
        cached=n(t,'cached_input_tokens')
        written=long_write=0
        if key == 'claude':
            names=obj.get('modelUsage') or {}
            if len(names)==1:
                model=next(iter(names))
            cached=n(t,'cache_read_input_tokens')
            written=n(t,'cache_creation_input_tokens')
            long_write=min(written,n(t.get('cache_creation') or {},'ephemeral_1h_input_tokens'))
            inp+=cached+written
        parts.append(dict(model=model,input=inp,output=out,total=inp+out,cached=min(inp,cached),
                          written=written,longWrite=long_write))
    totals={k:sum(item[k] for item in parts) for k in ('input','output','total')}
    for item in parts:
        if type(item['model']) is not str or not MODEL.fullmatch(item['model']):
            item['model']=''
    details={'parts':parts}
    amount=obj.get('total_cost_usd')
    if type(amount) in (float,int) and (amount==0 or 1e-15<=amount<=1000000):
        details['usd']=amount
    return (totals if totals['total'] else None),details


def usage(key,obj):
    return metrics(key,obj)[0]


def decode(key, raw):
    if len(raw) > 2_000_000:
        raise RuntimeError()
    answer = ''
    if key == 'codex':
        obj = None
        for line in raw.splitlines():
            if not line.strip():
                continue
            event = json.loads(line)
            if event['type'] == 'item.completed' and event['item']['type'] == 'agent_message':
                answer = event['item']['text']
            elif event['type'] == 'turn.completed':
                obj = event
        if obj is None:
            raise RuntimeError()
    else:
        obj = json.loads(raw)
        if key == 'claude' and obj['type'] == 'result' and obj['is_error'] is False:
            answer = obj['result']
        elif key == 'gemini' and not obj.get('error'):
            answer = obj['response']
    if type(answer) is not str or not 0 < len(answer.strip()) or len(answer) > 32000:
        raise RuntimeError()
    tokens,billing=metrics(key,obj)
    return {'answer':answer,'usage':tokens,'billing':billing}


class ProviderError(RuntimeError):
    pass


def failure(key, raw):
    # La salida de error puede contener datos privados. Solo comunicar categorías conocidas.
    text = raw.lower()
    name = NAMES[key]
    if b'model_not_found' in text or b'unknown model' in text or b'invalid model' in text:
        return ProviderError(name+' no admite ese modelo para tu cuenta. Edita el perfil y deja Modelo en blanco o elige otro.')
    if any(code in text for code in (b'not logged in', b'authentication', b'login required', b'unauthorized', b'401')):
        return ProviderError('Comprueba la sesión de '+name+' en Conexiones.')
    if b'rate_limit' in text or b'quota' in text or b'429' in text or b'usage limit' in text:
        return ProviderError('Se alcanzó un límite de uso de '+name+'.')
    return ProviderError(name+' no devolvió una respuesta válida. Comprueba el modelo, la conexión y la sesión.')


def invoke(key, model, instructions, data, stop=None, images=(), web=False):
    path = cli(key)
    if not path or (model and not MODEL.fullmatch(model)):
        raise RuntimeError()
    # Sin separadores opcionales: el contexto se paga en cada consulta.
    payload = json.dumps(data, ensure_ascii=False, separators=(',', ':'))
    with tempfile.TemporaryDirectory(prefix='sala-') as cwd:
        if key == 'claude':
            args = [path, *(CLAUDE_WEB if web else CLAUDE), '--system-prompt', instructions]
        elif key == 'codex':
            # La búsqueda es del proveedor. El proceso local sigue sin shell, red ni escritura.
            args = [path, *('web_search="live"' if web and a == 'web_search="disabled"' else a for a in CODEX)]
            if path == BUNDLED:
                args.extend(['--disable','plugins','--disable','multi_agent_v2'])
            payload = instructions + '\n' + payload
        else:
            policy = Path(cwd)/'sala.toml'
            policy.write_text('[[rule]]\ntoolName = "*"\ndecision = "deny"\npriority = 900\n'+
                              ('[[rule]]\ntoolName = "google_web_search"\ndecision = "allow"\npriority = 999\n' if web else ''))
            settings = Path(cwd)/'.gemini/settings.json'
            settings.parent.mkdir()
            settings.write_text(json.dumps({
                'hooksConfig': {'enabled': False}, 'skills': {'enabled': False},
                'tools': {'core': ['google_web_search' if web else 'sala_no_tools']}, 'telemetry': {'enabled': False},
                'context': {'fileName': 'SALA_NO_CONTEXT.md'},
                'admin': {k: {'enabled': False} for k in ('mcp', 'skills', 'extensions')}}))
            args = [path, '--output-format', 'json', '--admin-policy', str(policy),
                    '--extensions', 'sala_none', '-p', instructions]
            # Evitar la expansión de menciones de archivos de la CLI.
            payload = payload.replace('@', r'\u0040')
        if model:
            args += ['--model', model]
        if key == 'codex':
            for image in images:
                args.extend(['--image', str(image)])
            args.append('-')
        with subprocess.Popen(args, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, env=environment(), cwd=cwd,
                              start_new_session=True) as proc:
            # La planificación con referencias visuales y el montaje pueden requerir
            # varios minutos. La señal de cancelación se sigue comprobando cada 0,5 s.
            deadline = time.monotonic() + (90 if stop is None else 600 if images or web else 180)
            pending = payload.encode()
            while True:
                try:
                    raw, _ = proc.communicate(pending, timeout=.5)
                    break
                except subprocess.TimeoutExpired:
                    pending = None
                    if time.monotonic() >= deadline or (stop and stop.is_set()):
                        try:
                            os.killpg(proc.pid, signal.SIGKILL)
                        except ProcessLookupError:
                            pass
                        proc.communicate()
                        raise
            if proc.returncode:
                raise failure(key, raw)
            try:
                return decode(key, raw)
            except (ValueError, KeyError, TypeError, AttributeError):
                raise RuntimeError() from None
