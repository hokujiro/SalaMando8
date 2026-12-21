"""Prueba visual de carpeta, aislamiento real de macOS y Git con un proveedor simulado."""
import os
from pathlib import Path
import tempfile
import subprocess
from playwright.sync_api import sync_playwright

base=Path(__file__).resolve().parents[1]
script='''#!/usr/bin/env python3
import sys,json
text=sys.stdin.read()
if not text:sys.exit(1)
data=json.loads(text[text.index('{"proyecto"'):])
assert 'herramientas' in data
seen=data['resultados']
steps=[
 dict(tipo='listar'),
 dict(tipo='leer',ruta='demo.py'),
 dict(tipo='reemplazar',ruta='demo.py',anterior='return 0',nuevo='return 1'),
 dict(tipo='comando',id=1),
 dict(tipo='prueba',id=1),
 dict(tipo='estado'),
 dict(tipo='commit',mensaje='Ajustar valor de retorno'),
 dict(tipo='diff')]
if len(seen)<len(steps):
    out=dict(herramienta=steps[len(seen)])
else:
    assert 'return 0' in seen[1]['output']
    assert seen[3]['code']==0 and 'demo.py' in seen[3]['output']
    assert seen[4]['code']==0 and 'OK' in seen[4]['output']
    assert seen[6]['commit'] and '+    return 1' in seen[7]['output']
    out=dict(respuesta='Archivo corregido en la rama privada.',resumen='Pruebas superadas')
print(json.dumps(dict(type='item.completed',item=dict(type='agent_message',text=json.dumps(out)))))
print(json.dumps(dict(type='turn.completed',usage=dict(input_tokens=12,output_tokens=2))))
'''


def capture(label):
    if os.getenv('SALA_CAPTURAS'):
        page.screenshot(path=str(Path(os.getenv('SALA_CAPTURAS'))/(label+'.png')))


with tempfile.TemporaryDirectory() as d,sync_playwright() as pw:
    temp=Path(d)
    source=temp/'Proyecto temporal'
    source.mkdir()
    (source/'demo.py').write_text('def contador():\n    return 0\n')
    outside=temp/'testigo'
    outside.write_text('archivo externo')
    (source/'test_demo.py').write_text(f"""
import os,socket,unittest
from pathlib import Path
from demo import contador
class Test(unittest.TestCase):
    def test_resultado(self):
        self.assertEqual(contador(),1)
        self.assertNotIn('PRIVADO_SALA',os.environ)
        with self.assertRaises(PermissionError):Path({str(outside)!r}).read_text()
        with self.assertRaises(PermissionError):Path({str(outside)!r}).write_text('cambiado')
        with self.assertRaises(PermissionError):
            with socket.socket() as s:s.bind(('127.0.0.1',0))
        Path('temporal').write_text('resultado')
""")
    subprocess.run(['/usr/bin/git','init','-q'],cwd=source,check=True)
    for name in ['claude','codex','gemini']:
        path=temp/name
        path.write_text(script);path.chmod(0o700)
    env=dict(os.environ,BROWSER='/usr/bin/true',SALA_PORT='48742',SALA_DATA_DIR=d,
             PATH=d+':'+os.environ['PATH'],PRIVADO_SALA='no heredar')
    server=subprocess.Popen(['./Abrir.command'],cwd=base,env=env,stdout=subprocess.PIPE)
    try:
        url=server.stdout.readline().decode().strip()
        assert url.endswith('48742')
        browser=pw.chromium.launch()
        page=browser.new_page(viewport=dict(width=1420,height=950))
        page.set_default_timeout(6000)
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto(url)
        page.evaluate("()=>{write(profileKey,{engine:'codex'});create('Materiales',false,'Preparar documentación');chat(1)}")
        page.click('#openWorkspace')
        page.fill('#folderPath',str(source))
        assert not page.locator('#folderBox :checked').count()
        page.check('[data-member="1"] input[value=commit]')
        page.check('[data-member="1"] input[value=test]')
        page.check('[data-member="1"] input[value=command]')
        assert page.locator('#folderBox :checked').count()==6
        page.fill('#tests','python3 -m unittest discover')
        page.fill('#commands','ls -la')
        capture('workspace')
        page.click('#saveFolder')
        page.locator('#folderBox').wait_for(state='hidden')
        page.reload()
        page.get_by_role('button',name='Permisos',exact=True).click()
        page.locator('#folderPath').wait_for()
        assert page.locator('#folderBox :checked').count()==6
        page.set_viewport_size(dict(width=375,height=812))
        assert page.evaluate('modal.scrollWidth<=modal.clientWidth')
        capture('workspace-mobile')
        page.set_viewport_size(dict(width=1420,height=950))
        page.click('form [aria-label=Cerrar]')
        page.fill('#draft','Corrige el resultado y ejecuta las pruebas.')
        page.click('#runTask')
        page.uncheck('#useFolder')
        assert 'workspace' not in page.inner_text('.inspect pre')
        page.check('#useFolder')
        assert page.input_value('#callLimit')=='13'
        capture('workspace-launch')
        page.click('#launch')
        for _ in range(150):
            if page.evaluate('p.runs[0].done'):break
            page.wait_for_timeout(150)
        assert page.evaluate('p.runs[0].done&&!p.runs[0].failed'),(page.evaluate('p.runs[0].events'),errors)
        assert page.evaluate("p.runs[0].calls===9&&totals(1).total===126")
        assert 'return 0' in (source/'demo.py').read_text()
        assert not (source/'temporal').exists() and outside.read_text()=='archivo externo'
        assert 'Prueba' in page.inner_text('#log')
        page.click('.reviewFiles')
        page.locator('[data-apply-file]').wait_for()
        assert 'return 1' in page.inner_text('#fileDelivery')
        assert page.is_visible('#commitsDownload')
        capture('workspace-diff')
        page.once('dialog',lambda dialog:dialog.accept())
        page.click('[data-apply-file]')
        page.get_by_text('demo.py · Aplicado').wait_for()
        assert (source/'demo.py').read_text()=='def contador():\n    return 1\n'
        page.click('form [aria-label=Cerrar]')
        page.evaluate("()=>create('Otro')")
        page.click('#openWorkspace')
        page.locator('#folderPath').wait_for()
        assert page.input_value('#folderPath')==''
        assert not page.locator('#folderBox :checked').count()
        assert not errors,errors
        print('OK · Configuración, aislamiento de macOS, comando, pruebas, Git, diff, aprobación y proyectos')
        browser.close()
    finally:
        server.terminate()
        server.wait()
