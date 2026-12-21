"""Servidor y cuenta efímeros. Blender y FFmpeg reales, sin consumir cuota."""
import os
import subprocess
import tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

base=Path(__file__).resolve().parents[1]
script='''#!/usr/bin/env python3
import sys,json
from pathlib import Path
if 'login' in sys.argv:sys.exit(0)
text=sys.stdin.read()
assert text
if 'Diseña desde cero' in text:
    assert sys.argv.count('--image')==1
    roles=[dict(nombre=name,rol=role,jefe=int(i>0),proveedor='codex',modelo='',motivo='Cuenta local',
        skill='Conservar el estilo',tarea='Prepara la entrega') for i,(name,role) in enumerate(
        [('Eva','Producción'),('Luis','Modelado'),('Marta','Sonido')])]
    out=dict(nombre='Del metal al queso',analisis='Comercios de barrio',propuesta='Render 3D',criterios='Rótulos legibles',equipo=roles,
             entrega='Vídeo',video=True,directorVisual=0,pasos=[dict(titulo='Arte',agente=2,tarea='Mesa',depende=[]),
             dict(titulo='Audio',agente=3,tarea='Música',depende=[]),dict(titulo='Dirección',agente=1,tarea='Supervisar',depende=[1,2])])
    out.update(tokensTommy=22000,estrategia='Verificar las dependencias')
    for a in roles:a['tokens']=8000
    for i,step in enumerate(out['pasos']):step.update(vueltas=2 if i==0 else 1,control='¿Entregado?')
elif 'Eres el responsable directo del autor' in text:
    out=dict(aprobar=True,motivo='He verificado el paso')
elif 'Presenta a Tommy Tomato' in text:
    data=json.loads(text.split(chr(10))[-1])
    out=dict(resumen='Propuesta del agente',pasos=[dict(numero=s['numero'],acciones=['Explorar','Comprobar'],decision='Usar referencia',prueba='Revisión') for s in data['pasos_asignados']])
elif 'Revisa la propuesta de este especialista' in text:
    out=dict(aprobar=True,motivo='El método es adecuado')
elif 'Integra los trabajos' in text:
    out=dict(resumen='Guion',verificacion='Aprobado',pendientes='',archivos=[dict(nombre='guion.md',contenido='Taller')])
elif 'control visual de Sala' in text:
    assert sys.argv.count('--image')==2
    out=dict(aprobar=True,informe='Identidad confirmada')
elif 'dirección de un videoclip' in text:
    assert 'Mi entrega' in text
    out=json.loads(Path(__file__).with_name('montaje.json').read_text())
else:
    out=dict(respuesta='Mi entrega',resumen='Actuación completada',decision='sí',decision_publica='Elegí una prueba concreta')
print(json.dumps(dict(type='item.completed',item=dict(type='agent_message',text=json.dumps(out)))))
print(json.dumps(dict(type='turn.completed',usage=dict(input_tokens=6,output_tokens=4))))
'''

with tempfile.TemporaryDirectory() as d,sync_playwright() as pw:
    path=Path(d)/'codex'
    path.write_text(script)
    path.chmod(0o700)
    path.with_name('montaje.json').write_bytes((base/'tests/montaje-demo.json').read_bytes())
    env=dict(os.environ,BROWSER='/usr/bin/true',SALA_PORT='48750',SALA_DATA_DIR=d,PATH=d+':'+os.environ['PATH'])
    server=subprocess.Popen(['./Abrir.command'],cwd=base,env=env,stdout=subprocess.PIPE)
    errors=[]
    try:
        url=server.stdout.readline().decode().strip()
        assert url=='http://127.0.0.1:48750',url
        browser=pw.chromium.launch()
        page=browser.new_page(viewport=dict(width=1320,height=880))
        page.set_default_timeout(15000)
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto(url)
        page.evaluate("()=>{write(profileKey,{engine:'codex',skills:[]});chat(1)}")
        def step(action):
            page.click('[data-film="'+action+'"]')
        def wait(stage):
            for _ in range(250):
                actual=page.evaluate("filmVisible?.stage")
                if actual==stage:return
                if actual=='error' or page.locator('#filmError').inner_text():break
                page.wait_for_timeout(200)
            raise AssertionError((stage,actual))
        page.click('#filmCreate')
        page.fill('#filmBrief','Crea un vídeo 3D del taller y la quesería.')
        page.set_input_files('#filmFile',str(base/'docs/piloto-manuel-teruel.mp4'))
        step('send')
        wait('proposal')
        page.fill('#filmSeconds','5')
        page.select_option('select[name=resolution]','360')
        manual=not os.getenv('SALA_AUTOMATICO')
        if manual:page.check('#filmGate')
        page.fill('#filmTokens','8000')
        assert page.evaluate('catalog.length===1 && !filmVisible.approved && !filmVisible.runs.length')
        assert page.locator('.filmRole').count()==3
        if os.getenv('SALA_CAPTURAS'):page.screenshot(path=str(Path(os.getenv('SALA_CAPTURAS'))/'propuesta.png'))
        step('approve')
        wait('gate' if manual else 'done')
        assert page.evaluate('catalog.length===2 && id===filmVisible.id && p.people.length===5 && p.people[4].boss==="2" && settings(3).skills.length===1')
        assert page.evaluate('p.runs[0].events.filter(e=>e.kind==="report").length===3')
        page.reload()
        page.click('#openStudio')
        page.click('[data-film^="open-"]')
        if manual:
            wait('gate')
            step('accept')
        wait('done')
        assert page.evaluate('filmVisible.result.audio && filmVisible.result.seconds===5 && filmVisible.calls.length===10 && filmVisible.delivery.archivos.length===1')
        with page.expect_download() as download:step('file-final.mp4')
        assert download.value.path().stat().st_size>10000
        step('track')
        assert page.locator('#runDetail').is_visible()
        page.keyboard.press('Escape')
        page.click('#openStudio')
        page.click('[data-film^="open-"]')
        step('org')
        assert page.locator('[data-person="4"]').count()>=1
        assert not errors,errors
        print('OK · Vídeo, propuesta, aprobación, equipo, informes, recarga, piloto, exportación MP4 y descarga')
        browser.close()
    except Exception:
        print(errors,flush=True)
        if 'page' in locals():
            try:print(page.evaluate("[document.body?.innerText.slice(-450),document.querySelector('#filmError')?.textContent,typeof filmVisible==='object'&&filmVisible?.error]"))
            except Exception:pass
            if os.getenv('SALA_CAPTURAS'):page.screenshot(path=str(Path(os.getenv('SALA_CAPTURAS'))/'error.png'))
        raise
    finally:
        server.terminate()
        server.wait(timeout=6)
