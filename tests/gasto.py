"""Presupuestos y precios desde el navegador, con una CLI local simulada y una base efímera."""
from pathlib import Path
import tempfile
import subprocess
import os
from playwright.sync_api import sync_playwright

base=Path(__file__).resolve().parents[1]
url='http://127.0.0.1:48747'
script='''#!/usr/bin/env python3
import sys,json
text=sys.stdin.read()
assert 'spendLimit' not in text and 'tracking' not in text
answer='Recomendación de cámara'
if '{"proyecto"' in text:
    answer=json.dumps(dict(respuesta='Plano final',resumen='Cámara lista'))
print(json.dumps(dict(type='item.completed',item=dict(type='agent_message',text=answer))))
print(json.dumps(dict(type='turn.completed',usage=dict(input_tokens=8000,output_tokens=2000,cached_input_tokens=3000))))
'''


def wait(condition):
    for _ in range(90):
        if page.evaluate(condition):
            return
        page.wait_for_timeout(100)
    raise AssertionError((condition,errors,page.inner_text('form')[:1200]))


def shot(name):
    if os.getenv('SALA_CAPTURAS'):
        page.screenshot(path=str(Path(os.getenv('SALA_CAPTURAS'))/(name+'.png')))


with tempfile.TemporaryDirectory() as d,sync_playwright() as pw:
    for name in ('codex','claude','gemini'):
        path=Path(d)/name
        path.write_text(script)
        path.chmod(0o700)
    env=dict(os.environ,BROWSER='/usr/bin/true',SALA_PORT='48747',SALA_DATA_DIR=d,PATH=d+':'+os.environ['PATH'])
    server=subprocess.Popen(['./Abrir.command'],cwd=base,env=env,stdout=subprocess.PIPE)
    try:
        assert server.stdout.readline().decode().strip()==url
        browser=pw.chromium.launch()
        page=browser.new_page(viewport=dict(width=1320,height=900))
        page.set_default_timeout(6000)
        click=page.click
        fill=page.fill
        errors=[]
        page.on('pageerror',lambda e: errors.append(str(e)))
        page.on('dialog',lambda msg: msg.accept())
        page.goto(url)
        page.evaluate("()=>{create('Productora',false,'Preparar el rodaje','Ana','codex');chat(2)}")
        click('#openSpend')
        click('[data-sp=limit]')
        fill('[name=spendTokens]','12000')
        fill('[name=spendUsd]','0.06')
        click('[data-sp=save]')
        wait("document.querySelector('.spMeter')")
        click('form [aria-label="Cerrar"]')
        fill('#draft','Preparar el guion técnico')
        click('#runTask')
        click('#spendOptions summary')
        fill('[name=spendTokens]','11500')
        click('#launch')
        wait('p.runs.at(-1)?.done')
        assert not page.evaluate('p.runs.at(-1).failed')
        wait("document.querySelector('#spendToast')")
        click('#spendToast .inline')
        wait("document.querySelectorAll('.spPolicy').length===3")
        click('[data-sp=read]')
        wait("!document.querySelector('.spDot')")
        click('.spTabs [data-sp=rates]')
        click('[data-sp=rate][data-model=""]')
        for n,value in enumerate(['2','12','.20','2']):
            fill(f'[name=spRate{n}]',value)
        click('[data-sp=save]')
        wait("spendView.data.custom.length===1")
        click('[data-sp=agents]')
        assert '0,0346 USD' in page.inner_text('.spMetrics')
        shot('consumo')
        click('[data-sp=agent][data-subject="2"]')
        click('[data-sp=limit]')
        fill('[name=spendTokens]','18000')
        page.check('[name=spendPause]')
        shot('presupuesto')
        click('[data-sp=save]')
        wait("document.querySelector('.spMeter')")
        click('[data-sp=task]')
        assert 'Preparar el guion técnico' in page.inner_text('#spendHub')
        assert '11.500' in page.inner_text('.spMeter')
        click('[data-sp=tracking]')
        assert 'Ver coste' in page.inner_text('#runDetail')
        wait("document.querySelector('#taskCost').textContent.includes('0,0346 USD')")
        click('form [aria-label="Cerrar"]')
        fill('#draft','Recomienda una cámara')
        click('footer .provider')
        click('form .primary')
        wait("document.querySelector('#log').textContent.includes('Recomendación de cámara')")
        wait("spendUnread===3")
        click('#openSpend')
        wait("document.querySelector('.spMetrics')")
        assert '0,0692 USD' in page.inner_text('.spMetrics')
        click('[data-sp=tasks]')
        assert page.locator('.spRow').count()==2
        shot('tareas')
        click('[data-sp=projects]')
        assert page.locator('.spRow').count()==2
        page.select_option('#spPeriod','month')
        wait("document.querySelector('#spPeriod')?.value==='month'")
        page.set_viewport_size(dict(width=375,height=790))
        for t in ('agents','tasks','projects','limits','rates','alerts'):
            click('.spTabs [data-sp='+t+']')
            assert page.evaluate('modal.scrollWidth<=modal.clientWidth+1'),t
            if t=='tasks':shot('movil')
        page.set_viewport_size(dict(width=1300,height=880))
        page.reload()
        click('#openSpend')
        wait("document.querySelector('.spMetrics')")
        assert '0,0692 USD' in page.inner_text('.spMetrics')
        click('[data-sp=limits]')
        assert page.locator('.spBars').count()==3
        click('form [aria-label="Cerrar"]')
        page.evaluate('chat(2)')
        fill('#draft','Comprobar el presupuesto')
        click('#runTask')
        click('#launch')
        wait("p.runs.at(-1).budgetHold?.actor===2")
        click('aside [onclick="taskList()"]')
        page.locator('.runItem .grow').filter(has_text='Comprobar el presupuesto').click()
        page.locator('#runDetail button').filter(has_text='Ver coste').click()
        click('.spTabs [data-sp=limits]')
        click('[data-sp=limit][data-scope=agent]')
        click('[data-sp=remove]')
        wait("!document.querySelector('#spendEdit')")
        click('form [aria-label="Cerrar"]')
        click('aside [onclick="taskList()"]')
        page.locator('.runItem .grow').filter(has_text='Comprobar el presupuesto').click()
        click('#runDetail [data-action=resume]')
        wait('p.runs.at(-1).done')
        assert not errors,errors
        print('Panel de consumo, precios, avisos, pausa y reanudación, móvil e historial correctos.')
    finally:
        server.terminate()
        server.wait(timeout=10)
