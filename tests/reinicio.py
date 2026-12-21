"""Reinicia dos servidores de prueba durante una corrección. CLI simuladas, sin cuentas."""
import os
import subprocess
import tempfile
import time
from pathlib import Path
from playwright.sync_api import sync_playwright

base=Path(__file__).resolve().parents[1]
script='''#!/usr/bin/env python3
import sys,json,time
from pathlib import Path
folder=Path(__file__).parent
key=Path(sys.argv[0]).name
text=sys.stdin.read()
if not text:sys.exit(1)
data=json.loads(text[text.index('{"proyecto"'):])
name=data['perfil']['name']
phase=data['fase']
with (folder/'calls').open('a') as f:print(name+' '+phase,file=f)
def wait(file):
    for _ in range(160):
        if (folder/file).exists():return
        time.sleep(.1)
    sys.exit(2)
out=dict(respuesta='Versión inicial '+name,resumen='Informe '+name)
if phase=='encargo' and name=='Líder':
    out['delegar']=[dict(id=a['id'],tarea='Prepara la entrega '+a['name']) for a in data['subordinados']]
elif phase=='encargo':
    (folder/name).touch()
    wait('Ana');wait('Bea')
    wait('continuar')
elif phase=='revisión':
    assert name=='Líder'
    if data['rondas_disponibles']==2:
        assert data['entregas'][0]['entrega']=='Versión inicial Ana'
        out.update(decision='corregir',criterio='Falta justificar el tiempo',corregir=[dict(id=3,tarea='Añade el plazo')])
    else:
        assert data['entregas'][0]['entrega']=='En cuatro días'
        assert data['entregas'][1]['entrega']=='Versión inicial Bea'
        out.update(decision='aprobar',criterio='Plazo verificado',respuesta='Listo en cuatro días')
elif phase=='corrección':
    assert name=='Ana' and data['indicacion']=='Añade el plazo'
    assert data['entrega_anterior']=='Versión inicial Ana' and data['perfil']['memory']=='Informe Ana'
    assert 'Versión inicial Bea' not in text
    (folder/'correccion').touch()
    wait('fin')
    out.update(respuesta='En cuatro días',resumen='Plazo de cuatro días')
out=json.dumps(out)
if key=='gemini':
    print(json.dumps(dict(response=out,stats=dict(models=dict(test=dict(tokens=dict(prompt=10,candidates=2,total=12)))))))
elif key=='codex':
    print(json.dumps(dict(type='item.completed',item=dict(type='agent_message',text=out))))
    print(json.dumps(dict(type='turn.completed',usage=dict(input_tokens=6,output_tokens=4))))
else:
    print(json.dumps(dict(type='result',is_error=False,result=out,usage=dict(input_tokens=2,output_tokens=1))))
'''


def wait_page(test):
    for _ in range(100):
        if page.evaluate(test):return
        page.wait_for_timeout(120)
    raise AssertionError((test,errors,page.evaluate('p.runs[0]')))


def wait_file(path):
    for _ in range(100):
        if path.exists():return
        time.sleep(.1)
    raise AssertionError(path.name)


def start():
    server=subprocess.Popen(['./Abrir.command'],cwd=base,env=env,stdout=subprocess.PIPE)
    assert server.stdout.readline().decode().strip()==url
    return server


def halt():
    server.terminate()
    server.wait(timeout=6)


def screenshot(page,name):
    if os.getenv('SALA_CAPTURAS'):
        page.screenshot(path=str(Path(os.getenv('SALA_CAPTURAS'))/(name+'.png')))


with tempfile.TemporaryDirectory() as d,sync_playwright() as pw:
    root=Path(d)
    for name in ['claude','codex','gemini']:
        path=root/name
        path.write_text(script);path.chmod(0o700)
    env=dict(os.environ,BROWSER='/usr/bin/true',SALA_PORT='48739',SALA_DATA_DIR=d,PATH=d+':'+os.environ['PATH'])
    url='http://127.0.0.1:48739'
    server=start()
    try:
        browser=pw.chromium.launch()
        page=browser.new_page(viewport=dict(width=1320,height=900))
        page.set_default_timeout(10000)
        errors=[]
        page.on('pageerror',lambda e:errors.append(str(e)))
        page.goto(url)
        page.evaluate("""()=>{
          create('Taller',false,'Preparar un informe','Líder','codex')
          for(const [name,engine] of [['Ana','claude'],['Bea','gemini']]){
            p.people.push({name,engine,memberId:id+':'+p.people.length,role:'Redacción',boss:'2',status:'Activo',messages:[],draft:''})
          }
          save();chat(2)
        }""")
        page.fill('#draft','Preparad un informe de lanzamiento y estimad cuánto tiempo llevará.')
        page.click('#runTask')
        page.select_option('select[name=parallel]','2')
        assert page.input_value('#callLimit')=='14'
        page.fill('#callLimit','15')
        assert page.is_disabled('#launch')
        page.fill('#callLimit','7')
        screenshot(page,'config')
        page.set_viewport_size(dict(width=375,height=812))
        assert page.evaluate('modal.scrollWidth<=modal.clientWidth')
        screenshot(page,'config-small')
        page.set_viewport_size(dict(width=1320,height=900))
        page.click('#launch')
        wait_file(root/'Ana');wait_file(root/'Bea')
        wait_page('working(p.runs[0]).length===2')
        page.click('.runMore')
        assert '3 / 7' in page.inner_text('.runStats') and '2 / 2' in page.inner_text('.runStats')
        screenshot(page,'live')
        page.click('#runDetail [data-action=pause]')
        wait_page('p.runs[0].paused')
        (root/'continuar').touch()
        wait_page('working(p.runs[0]).length===0')
        halt()
        server=start()
        page.click('#runDetail [data-action=resume]')
        wait_file(root/'correccion')
        wait_page("p.runs[0].events.some(e=>e.kind==='correction')")
        halt()
        page.wait_for_timeout(1600)
        server=start()
        wait_page('p.runs[0].recoveries===1')
        wait_page("liveStatus(p.runs[0],3)==='Corrigiendo'")
        screenshot(page,'restart')
        (root/'fin').touch()
        wait_page('p.runs[0].done')
        assert page.evaluate('!p.runs[0].failed && p.runs[0].calls===7'),page.evaluate('p.runs[0]')
        assert 'Plazo verificado' in page.inner_text('#runDetail')
        assert 'Listo en cuatro días' in page.inner_text('#log')
        assert page.evaluate("memory(3)==='Plazo de cuatro días'")
        assert page.evaluate("totals(3).total===6&&totals(3).unknown===1&&totals(4).total===12&&totals(2).total===30")
        assert page.evaluate('p.rooms.length===3')
        page.set_viewport_size(dict(width=375,height=812))
        assert page.evaluate('modal.scrollWidth<=modal.clientWidth')
        assert '7 / 7' in page.inner_text('.runStats') and '0 / 2' in page.inner_text('.runStats')
        screenshot(page,'completed-small')
        page.set_viewport_size(dict(width=1320,height=900))
        page.reload()
        wait_page('p.runs[0].events.length>0')
        page.evaluate('chat(3)')
        assert 'Añade el plazo' in page.inner_text('#log')
        assert 'Plazo verificado' in page.inner_text('#log')
        assert page.evaluate('totals(3).total===6&&totals(3).unknown===1')
        page.evaluate('chat(2)')
        screenshot(page,'history')
        page.click('aside .sideRow:has-text("Tareas")')
        page.click('.runItem .grow')
        assert 'Recuperación' in page.inner_text('#runDetail')
        calls=(root/'calls').read_text().splitlines()
        assert calls.count('Ana encargo')==calls.count('Bea encargo')==calls.count('Líder encargo')==1,calls
        assert calls.count('Líder revisión')==calls.count('Ana corrección')==2,calls
        assert len(calls)==7 and not errors,(calls,errors)
        print('OK · Pausa y reinicio, corrección interrumpida y retomada, reconexión, consumo, historial y móvil')
        browser.close()
    finally:
        if server.poll() is None:halt()
