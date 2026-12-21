"""Prueba del editor, la plantilla y la intervención de Dirección en una instalación efímera."""
import os
import subprocess
import tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

base=Path(__file__).resolve().parents[1]
script='''#!/usr/bin/env python3
import sys,json
text=sys.stdin.read()
if not text:sys.exit(1)
ctx=json.loads(text[text.index('{"proyecto"'):])
n=ctx.get('loop',{}).get('vuelta',0)
out=dict(respuesta='Mi propuesta '+str(n),resumen='Cambio de la vuelta '+str(n),decision='no' if n==1 else 'sí')
if ctx['paso']=='Revisar' and n==2 and ctx['loop']['hasta']=='human':
    assert ctx['loop']['indicacion']=='Mejora las pruebas'
print(json.dumps(dict(type='item.completed',item=dict(type='agent_message',text=json.dumps(out)))))
print(json.dumps(dict(type='turn.completed',usage=dict(input_tokens=6,output_tokens=4))))
'''

with tempfile.TemporaryDirectory() as d,sync_playwright() as pw:
    path=Path(d)/'codex'
    path.write_text(script)
    path.chmod(0o700)
    env=dict(os.environ,BROWSER='/usr/bin/true',SALA_PORT='48749',SALA_DATA_DIR=d,PATH=d+':'+os.environ['PATH'])
    server=subprocess.Popen(['./Abrir.command'],cwd=base,env=env,stdout=subprocess.PIPE)
    errors=[]
    try:
        url=server.stdout.readline().decode().strip()
        assert url=='http://127.0.0.1:48749'
        browser=pw.chromium.launch()
        page=browser.new_page(viewport=dict(width=1320,height=880))
        page.set_default_timeout(10000)
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto(url)
        page.evaluate("""()=>{
          create('Taller',false,'Preparar una propuesta','Lucas','codex')
          p.people.push({name:'Ana',engine:'codex',memberId:id+':3',role:'Diseño',boss:'2',status:'Activo',messages:[],draft:''})
          save();chat(2)
        }""")
        click=page.click
        def wait(expr):
            for _ in range(120):
                if page.evaluate(expr):return
                page.wait_for_timeout(120)
            raise AssertionError((expr,page.evaluate('p.runs.at(-1)')))
        def shot(name):
            if os.getenv('SALA_CAPTURAS'):
                page.screenshot(path=str(Path(os.getenv('SALA_CAPTURAS'))/(name+'.png')))
        click('#openFlows')
        click('[data-example=loop]')
        page.locator('.flowBody').nth(1).click()
        click('#stepLoop')
        page.fill('#loop-max','4')
        page.fill('#loop-tokens','8500')
        assert page.locator('#flowEdges path[stroke-dasharray]').count()==1
        shot('loops')
        page.set_viewport_size(dict(width=375,height=812))
        assert page.evaluate('flowEditor.scrollWidth<=flowEditor.clientWidth')
        shot('loop-movil')
        page.set_viewport_size(dict(width=1320,height=880))
        click('#saveFlow')
        click('#templateFlow')
        click('form .primary')
        assert page.evaluate("flowLibrary()[0].steps[1].loop.to==='p1'")
        click('#runFlow')
        assert page.input_value('#callLimit')=='17',page.input_value('#callLimit')
        click('#launch')
        wait('p.runs[0]?.done')
        assert page.evaluate('!p.runs[0].failed&&p.runs[0].calls===5'),page.evaluate('p.runs[0]')
        assert 'Vuelta 2 de 4' in page.inner_text('.loopBox')
        shot('loop-completo')
        page.keyboard.press('Escape')
        click('#openFlows')
        click('[data-use]')
        page.locator('.flowBody').nth(1).click()
        click('#stepLoop')
        page.select_option('[name=loop-until]','human')
        click('#runFlow')
        click('#launch')
        page.wait_for_selector('.loopControls')
        shot('loop-espera')
        page.reload()
        wait('p.runs[1]?.events.length')
        page.evaluate('runDetail(1)')
        page.fill('.loopBox textarea','Mejora las pruebas')
        click('[data-answer=repeat]')
        wait('Object.values(p.runs[1].loops)[0].iteration===2')
        click('[data-answer=accept]')
        wait('p.runs[1].done')
        assert page.evaluate('!p.runs[1].failed&&p.runs[1].calls===5'),page.evaluate('p.runs[1]')
        page.keyboard.press('Escape')
        click('#openFlows')
        click('#newFlow')
        page.fill('#stepTask','Prepara un plan')
        click('#nextStep')
        page.fill('#stepTask','Comprueba el plan')
        page.locator('.flowPort').nth(1).drag_to(page.locator('.flowBody').first)
        click('#flowHint button')
        click('#saveFlow')
        assert page.evaluate('p.flows[2].steps[1].loop.to===p.flows[2].steps[0].id')
        click('#backStep')
        click('.blockOptions summary')
        click('#insertTeam')
        assert page.locator('.flowBody').count()==4
        click('.blockOptions summary')
        page.select_option('#insertFlow','0')
        assert page.locator('.flowBody').count()==7
        click('#saveFlow')
        assert page.evaluate('p.flows[2].steps.length===7')
        assert not errors,errors
        print('OK · Loop visual, retorno, plantilla, límites, entrega única, intervención humana, recarga, equipo y subflujo')
        browser.close()
    except Exception:
        print(errors)
        if 'shot' in locals():shot('loop-error')
        raise
    finally:
        server.terminate()
        server.wait(timeout=6)
