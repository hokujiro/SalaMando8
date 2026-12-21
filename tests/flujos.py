"""Flujos visuales en un perfil temporal. Las tres CLI son locales y simuladas."""
import os
import subprocess
import tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

base=Path(__file__).resolve().parents[1]
script='''#!/usr/bin/env python3
import sys,json
from pathlib import Path
key=Path(sys.argv[0]).name
text=sys.stdin.read()
if not text:sys.exit(1)
data=json.loads(text[text.index('{"proyecto"'):])
name=data['perfil']['name']
phase=data['fase']
out=dict(respuesta='Trabajo de '+name,resumen='Informe de '+name)
if phase=='consulta':
    assert name=='Bea' and 'objetivo' not in data and 'memory' not in data['perfil']
    assert data['conversaciones'][-1]['mensaje']=='¿Cómo lo ves?'
    out=dict(respuesta='La opción B es viable.')
elif (phase=='paso' and data['paso']=='Propuesta') or phase=='encargo':
    if not data['conversaciones']:
        target=next(a['id'] for a in data['colegas'] if a['name']=='Bea')
        out=dict(consultar=dict(id=target,mensaje='¿Cómo lo ves?'))
    else:
        assert data['conversaciones'][-1]['mensaje']=='La opción B es viable.'
        out.update(decision='sí')
elif phase=='paso':
    assert data['paso']=='Entrega' and data['informes'][0]['decision']=='yes'
    assert data['informes'][0]['resumen']=='Informe de Ana'
    assert 'Trabajo de Ana' not in text
    out.update(respuesta='Resultado definitivo')
out=json.dumps(out)
if key=='gemini':
    print(json.dumps(dict(response=out,stats=dict(models=dict(test=dict(tokens=dict(prompt=10,candidates=2,total=12)))))))
elif key=='codex':
    print(json.dumps(dict(type='item.completed',item=dict(type='agent_message',text=out))))
    print(json.dumps(dict(type='turn.completed',usage=dict(input_tokens=6,output_tokens=4))))
else:
    print(json.dumps(dict(type='result',is_error=False,result=out,usage=dict(input_tokens=2,output_tokens=1))))
'''


def wait(test):
    for _ in range(120):
        if page.evaluate(test):return
        page.wait_for_timeout(120)
    raise AssertionError((test,errors,page.evaluate('p.runs.at(-1)')))


def shot(name):
    if os.getenv('SALA_CAPTURAS'):
        page.screenshot(path=str(Path(os.getenv('SALA_CAPTURAS'))/(name+'.png')))


def step(title,agent,task):
    page.fill('#stepTitle',title)
    page.select_option('#stepAgent',str(agent))
    page.fill('#stepTask',task)


def drag(selector,dx,dy):
    pos=page.locator(selector).first.bounding_box()
    x=pos['x']+pos['width']/2
    y=pos['y']+pos['height']/2
    page.mouse.move(x,y)
    page.mouse.down()
    page.mouse.move(x+dx,y+dy,steps=6)
    page.mouse.up()


with tempfile.TemporaryDirectory() as d,sync_playwright() as pw:
    root=Path(d)
    for name in ['claude','codex','gemini']:
        path=root/name
        path.write_text(script);path.chmod(0o700)
    env=dict(os.environ,BROWSER='/usr/bin/true',SALA_PORT='48745',SALA_DATA_DIR=d,PATH=d+':'+os.environ['PATH'])
    server=subprocess.Popen(['./Abrir.command'],cwd=base,env=env,stdout=subprocess.PIPE)
    try:
        url=server.stdout.readline().decode().strip()
        assert url=='http://127.0.0.1:48745'
        browser=pw.chromium.launch()
        page=browser.new_page(viewport=dict(width=1320,height=880))
        page.set_default_timeout(5000)
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto(url)
        page.evaluate("""()=>{
          create('Taller',false,'Preparar un informe','Lucas','codex')
          for(const [name,engine,role] of [['Ana','claude','Diseño'],['Bea','gemini','Pruebas']]){
            p.people.push({name,engine,memberId:id+':'+p.people.length,role,boss:'2',status:'Activo',messages:[],draft:''})
          }
          save();chat(2)
        }""")
        click=page.click
        click('#openFlows')
        shot('inicio')
        click('[data-example=decision]')
        shot('ejemplo')
        click('#flowBack')
        click('#newFlow')
        page.fill('#flowName','Revisión de una propuesta')
        step('Propuesta',3,'Prepara dos propuestas y comprueba su viabilidad.')
        original=page.locator('.flowNode').first.get_attribute('style')
        drag('.flowBody',50,34)
        assert page.locator('.flowNode').first.get_attribute('style')!=original
        click('#addStep')
        step('Entrega',2,'Prepara la entrega final.')
        page.locator('.flowPort').first.drag_to(page.locator('.flowBody').nth(1))
        assert page.locator('[data-rule]').count()==1
        page.locator('.flowPort').nth(1).click()
        page.locator('.flowBody').first.click()
        assert 'ciclo' in page.inner_text('#flowHint')
        page.select_option('[data-rule]','yes')
        page.fill('[data-question]','¿La propuesta es viable?')
        click('#addStep')
        step('Corregir',4,'Propón una corrección.')
        page.select_option('#newDependency','1')
        page.select_option('[data-rule]','no')
        click('#arrangeFlow')
        shot('editor')
        page.set_viewport_size(dict(width=375,height=812))
        wait("document.getElementById('flowScroll').scrollWidth<=376")
        shot('editor-movil')
        assert page.evaluate('flowEditor.scrollWidth<=flowEditor.clientWidth')
        page.set_viewport_size(dict(width=1320,height=880))
        click('#saveFlow')
        click('#templateFlow')
        page.fill('form [name=name]','Plantilla de revisión')
        click('form .primary')
        assert page.evaluate("!/(Ana|Bea|Lucas|agent|memory|permissions|messages|draft|Taller)/.test(JSON.stringify(flowLibrary()))")
        click('#flowBack')
        shot('biblioteca')
        click('[data-run]')
        page.fill('[name=flowGoal]','Lanzamiento privado de febrero')
        assert page.input_value('#callLimit')=='11'
        shot('ejecutar')
        click('#launch')
        wait('p.runs[0]?.done')
        assert not page.evaluate('p.runs[0].failed'),page.evaluate('p.runs[0]')
        assert page.evaluate("Object.values(p.runs[0].steps).map(s=>s.status).join()==='success,success,skipped'")
        assert page.evaluate('totals(2).total===10&&totals(3).total===6&&totals(4).total===12')
        assert page.locator('.flowProgress .skipped').count()==1
        shot('resultado')
        page.locator('.flowProgress .success').nth(1).locator('summary').click()
        assert 'Resultado definitivo' in page.inner_text('.flowProgress')
        page.reload()
        wait('p.runs[0]?.events.length')
        page.locator('aside .sideRow').filter(has_text='Ana · Bea').click()
        assert '¿Cómo lo ves?' in page.inner_text('#log') and 'La opción B es viable.' in page.inner_text('#log')
        shot('conversacion')
        page.locator('aside .contact').filter(has_text='Ana').click()
        page.fill('#draft','Consulta a Bea')
        click('#runTask')
        page.select_option('[name=chatLimit]','1')
        page.check('[name=guest][value="4"]')
        click('#launch')
        wait('p.runs[1]?.done')
        assert page.evaluate('!p.runs[1].failed&&p.runs[1].calls===3')
        assert page.evaluate("p.rooms.filter(r=>r.members.join()==='3,4').length===1")
        page.evaluate("create('Segundo',false,'Preparar un evento','Daniela','claude')")
        click('#openFlows')
        assert page.locator('#myFlows .flowItem').count()==0
        click('[data-use]')
        assert page.input_value('#stepAgent')==''
        page.locator('.flowBody').nth(1).click()
        assert page.input_value('#stepAgent')=='2'
        assert 'Lanzamiento privado' not in page.inner_text('#flowEditor')
        page.locator('.flowBody').first.click()
        page.select_option('#stepAgent','1')
        page.locator('.flowBody').nth(2).click()
        page.select_option('#stepAgent','2')
        click('#saveFlow')
        assert page.evaluate("p.flows.length===1&&p.runs.length===0&&p.rooms.length===0&&memory(2)===''")
        assert not errors,errors
        print('OK · Edición y arrastre, dependencias, ejecución, tres proveedores, consumo, recarga, chat autónomo, invitados, plantillas y móvil')
        browser.close()
    except Exception:
        print(errors)
        shot('error')
        raise
    finally:
        server.terminate()
        server.wait(timeout=6)
