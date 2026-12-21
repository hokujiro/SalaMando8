"""Servidor y cuenta efímeros. Referencias mixtas y solicitudes de Pinterest interceptadas, sin consumir cuota."""
import os
import json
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
sketch=dict(titulo='Composición',tarjetas=[dict(titulo='Cítricos',nota='Formas en tensión',ref=0,
    colores=['#fde288','#e65211','#239853'],formas=[['circulo',10,20,60,60,1],['triangulo',44,4,50,45,2]])])
if 'Diseña desde cero' in text:
    assert sys.argv.count('--image')==2 and 'referencia textual' in text and 'nota importante' in text
    roles=[dict(nombre=name,rol=role,jefe=int(i>0),proveedor='codex',modelo='',motivo='Cuenta local',
        skill='Claridad') for i,(name,role) in enumerate([('Eva','Coordinación'),('Luis','Diseño')])]
    out=dict(nombre='Identidad de un café',analisis='Elementos geométricos',propuesta='Manual de marca',
        criterios='Claridad',equipo=roles,entrega='Guía en Markdown',video=False,tablero=sketch,
        pasos=[dict(titulo='Concepto',agente=1,tarea='Dirección',depende=[]),
               dict(titulo='Marca',agente=2,tarea='Colores',depende=[1]),
               dict(titulo='Revisión',agente=1,tarea='Revisar',depende=[2])])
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
    assert 'Mi entrega' in text and 'cambio del usuario' in text
    out=dict(resumen='Guía completa',verificacion='Validada',pendientes='',archivos=[dict(nombre='marca.md',contenido='# Identidad')])
else:
    out=dict(respuesta='Mi entrega',resumen='Actuación completada',decision='sí',decision_publica='Elegí una prueba concreta')
    if 'Colores' in text:out['tablero']=sketch
print(json.dumps(dict(type='item.completed',item=dict(type='agent_message',text=json.dumps(out)))))
print(json.dumps(dict(type='turn.completed',usage=dict(input_tokens=6,output_tokens=4))))
'''

with tempfile.TemporaryDirectory() as d,sync_playwright() as pw:
    path=Path(d)/'codex'
    path.write_text(script)
    path.chmod(0o700)
    path.with_name('montaje.json').write_bytes((base/'tests/montaje-demo.json').read_bytes())
    env=dict(os.environ,BROWSER='/usr/bin/true',SALA_PORT='48753',SALA_DATA_DIR=d,PATH=d+':'+os.environ['PATH'])
    server=subprocess.Popen(['./Abrir.command'],cwd=base,env=env,stdout=subprocess.PIPE)
    errors=[]
    try:
        url=server.stdout.readline().decode().strip()
        assert url=='http://127.0.0.1:48753',url
        browser=pw.chromium.launch()
        page=browser.new_page(viewport=dict(width=1320,height=880))
        page.set_default_timeout(15000)
        page.on('pageerror',lambda e:errors.append(str(e)))
        posts=[]
        def pin(route):
            d=route.request.post_data_json
            if d['action']=='boards':
                return route.fulfill(json={'items':[{'id':'44','name':'Marca'}]})
            if d['action']=='pins':
                return route.fulfill(json={'items':[{'pin':'51','name':'Inspiración','thumbnail':'https://i.pinimg.com/test.jpg'}]})
            route.fulfill(json={'account':'ejemplo'})
        def action(route):
            d=route.request.post_data_json
            if d['action']!='publish':return route.continue_()
            posts.append(d)
            route.fulfill(json={'done':1,'board':'900'})
        page.route('https://i.pinimg.com/**',lambda r:r.abort())
        page.route('**/pinterest',pin)
        page.route('**/studio',action)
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
        def shot(name):
            if os.getenv('SALA_CAPTURAS'):page.screenshot(path=str(Path(os.getenv('SALA_CAPTURAS'))/(name+'.png')))
        page.fill('#filmBrief','Diseña la identidad visual de un café. Usa la estética del vídeo para orientar el diseño.')
        page.set_input_files('#filmFile',[str(base/'docs/piloto-manuel-teruel.mp4'),str(base/'docs/personaje.png')])
        page.set_input_files('#filmFile',dict(name='marca.txt',mimeType='text/plain',buffer=b'referencia textual'))
        page.fill('[data-note="1"]','nota importante')
        page.fill('#refLink','https://example.org/cafe')
        page.click('#addLink')
        page.click('#addNote')
        page.fill('[data-note="4"]','Evita los verdes azulados.')
        page.check('#wantBoard')
        assert page.locator('.refRow').count()==5
        shot('inicio')
        page.click('.pinConnect summary')
        page.click('.pinItems button')
        page.click('[data-pin-act=all]')
        page.locator('[data-drop="5"]').wait_for()
        assert page.locator('.refRow').count()==6
        page.click('[data-drop="5"]')
        assert page.locator('.refRow').count()==5
        step('send')
        wait('proposal')
        assert page.evaluate('catalog.length===1 && !filmVisible.approved && !filmVisible.runs.length')
        assert page.locator('.filmRole').count()==2 and page.locator('.planStep').count()==3
        assert page.locator('.routeNode').count()==3 and page.locator('.routeLoop').count()==1
        page.click('.routeNode[data-actor="3"]')
        assert 'Falta la propuesta' in page.inner_text('.routePlan')
        page.select_option('.routePlan select','1')
        assert '38.000 tokens' in page.inner_text('.routeHead')
        assert page.locator('#filmSeconds').count()==0 and page.locator('.concept svg').count()==1
        shot('plan')
        page.click('[data-step-index="0"] summary')
        page.fill('[data-step-index="0"] [data-property="tarea"]','cambio del usuario')
        page.fill('[data-step-index="0"] [data-property="vueltas"]','3')
        assert '3 vueltas' in page.locator('.routeNode').first.inner_text()
        page.click('[data-edit="step"]')
        page.click('[data-step-index="3"] [data-edit="removeStep"]')
        page.click('#accessOptional summary')
        local=Path(d)/'fuentes'
        local.mkdir()
        (local/'marca.txt').write_text('café')
        page.fill('#initiativePath',str(local))
        page.check('.agentAccess:first-child [data-perm=read]')
        page.once('dialog',lambda msg:msg.accept())
        step('approve')
        wait('done')
        assert page.evaluate("p.flows[0].steps[0].task==='cambio del usuario' && p.people.length===4 && catalog.length===2")
        assert page.locator('.boardList .concept').count()>=2
        shot('entrega')
        assert page.evaluate('p.workspace.grants[2][0]==="read"')
        assert not posts
        prompts=[]
        def decline(msg):
            prompts.append(msg.message)
            msg.dismiss()
        page.once('dialog',decline)
        step('publish-0')
        for _ in range(50):
            if prompts and page.evaluate('!filmWorking'):break
            page.wait_for_timeout(100)
        assert prompts and '@ejemplo' in prompts[0]
        assert not posts
        page.once('dialog',lambda msg:msg.accept())
        step('publish-0')
        for _ in range(50):
            if posts and page.evaluate('!filmWorking'):break
            page.wait_for_timeout(100)
        assert len(posts)==1 and posts[0]['images'][0].startswith('/9j/') and posts[0]['account']=='ejemplo'
        assert 'token' not in posts[0]
        with page.expect_download() as download:step('download-0')
        assert download.value.path().read_text()=='# Identidad'
        page.reload()
        page.click('#openStudio')
        page.click('[data-film^="open-"]')
        wait('done')
        step('track')
        assert page.locator('#runDetail').is_visible()
        page.evaluate("chat(3)")
        page.wait_for_function("document.querySelector('#log').innerText.includes('Elegí una prueba concreta')")
        assert 'Mi propuesta' in page.inner_text('#log') and 'Método aprobado' in page.inner_text('#log')
        page.click('.routeButton')
        page.locator('#liveAgentPlan .routeActions').first.wait_for()
        assert 'Aprobado por Tommy' in page.inner_text('#liveAgentPlan')
        assert 'Comprobar' in page.inner_text('#liveAgentPlan')
        page.select_option('#liveAgentPlan select','1')
        assert page.locator('#liveAgentPlan .routeNode').count()==3
        shot('mapa')
        assert not errors,errors
        print('OK · Referencias, plan editable, aprobación, pasos, tablero de agente, recarga y entrega de texto sin render')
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
