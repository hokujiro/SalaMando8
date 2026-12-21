"""Memoria en el navegador y reinicio del servidor. Proveedores locales de prueba."""
import os
import subprocess
import tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

base=Path(__file__).resolve().parents[1]
url='http://127.0.0.1:48746'
script='''#!/usr/bin/env python3
from pathlib import Path
import sys,json
provider=Path(sys.argv[0]).name
text=sys.stdin.read()
if not text:sys.exit(1)
if '{"proyecto"' not in text:
    data=json.loads(text[text.index('{"role"'):])
    assert 'trípode' in str(data['recuerdos']) and 'memorySelection' not in text
    out='Respuesta puntual con memoria'
else:
    data=json.loads(text[text.index('{"proyecto"'):])
    task=data['objetivo']
    if task=='Define la cámara':
        assert not data['recuerdos']
        out=dict(respuesta='Contiene una entrega privada',resumen='El alquiler se paga los lunes.',
            aprendizajes=[dict(titulo='Estabilidad de imagen',tipo='decision',
                texto='Para la cámara principal del rodaje usamos un trípode de carbono.',compartir=True),
                dict(titulo='Datos de contacto',tipo='limitacion',texto='Cámara con inventario interno.',compartir=False)])
    elif task=='Plan de cámara':
        assert provider=='claude'
        assert 'trípode' in str(data['recuerdos']) and 'inventario' not in text and 'lunes' not in text
        assert 'entrega privada' not in text and 'Define la cámara' not in text
        if not data['memoria'].get('busqueda'):
            out=dict(buscar_memoria='programación exterior')
        else:
            assert 'amanecer' in str(data['recuerdos'])
            out=dict(respuesta='Plan con luz natural',resumen='Rodaje al amanecer con soporte estable.')
    else:
        assert 'memoria' not in data and 'recuerdos' not in data and not data['perfil']['memory']
        out=dict(respuesta='Encargo aislado',resumen='No retener en memoria')
    out=json.dumps(out)
if provider=='claude':
    print(json.dumps(dict(type='result',is_error=False,result=out,usage=dict(input_tokens=2,output_tokens=1))))
else:
    print(json.dumps(dict(type='item.completed',item=dict(type='agent_message',text=out))))
    print(json.dumps(dict(type='turn.completed',usage=dict(input_tokens=6,output_tokens=4))))
'''


def wait(condition):
    for _ in range(160):
        if page.evaluate(condition):return
        page.wait_for_timeout(120)
    raise AssertionError((condition,errors,page.evaluate('p.runs.at(-1)')))


def start():
    server=subprocess.Popen(['./Abrir.command'],cwd=base,env=env,stdout=subprocess.PIPE)
    assert server.stdout.readline().decode().strip()==url
    return server


def shot(name):
    if os.getenv('SALA_CAPTURAS'):
        page.screenshot(path=str(Path(os.getenv('SALA_CAPTURAS'))/(name+'.png')))


def finish():
    click('#launch')
    wait('p.runs.at(-1)?.done')
    assert not page.evaluate('p.runs.at(-1).failed'),page.evaluate('p.runs.at(-1)')


with tempfile.TemporaryDirectory() as d,sync_playwright() as pw:
    for name in ('codex','claude','gemini'):
        path=Path(d)/name
        path.write_text(script)
        path.chmod(0o700)
    env=dict(os.environ,BROWSER='/usr/bin/true',SALA_PORT='48746',SALA_DATA_DIR=d,PATH=d+':'+os.environ['PATH'])
    server=start()
    try:
        browser=pw.chromium.launch()
        page=browser.new_page(viewport=dict(width=1320,height=900))
        page.set_default_timeout(7000)
        click=page.click
        fill=page.fill
        errors=[]
        page.on('pageerror',lambda e: errors.append(str(e)))
        page.on('dialog',lambda msg:msg.accept())
        page.goto(url)
        page.evaluate("""()=>{
          create('Productora',false,'Preparar el rodaje','Lucas','codex')
          p.people.push({name:'Ana',engine:'claude',memberId:id+':3',role:'Fotografía',boss:'2',status:'Activo',messages:[],draft:''})
          save();chat(2)
        }""")
        fill('#draft','Define la cámara')
        click('#runTask')
        page.uncheck('#delegate')
        finish()
        click('.memoryReceipt button')
        wait("document.querySelectorAll('.memoryCard').length===3")
        click('.memoryReturn button')
        click('#newMemory')
        fill('#memoryEdit [name=title]','Programación exterior')
        fill('#memoryEdit [name=body]','Empezamos al amanecer para aprovechar la luz natural.')
        click('#memoryEdit .primary')
        wait("document.querySelectorAll('.memoryCard').length===4")
        shot('biblioteca')
        click('[data-scope=team]')
        wait("document.querySelectorAll('.memoryCard').length===2")
        fill('#memoryQuery','tripode')
        wait("document.querySelectorAll('.memoryCard').length===1")
        click('[data-action=pin]')
        wait("document.querySelector('.fixedNote')")
        shot('filtrado')
        click('[data-action=edit]')
        fill('#memoryEdit [name=title]','Trípode de cámara')
        click('#memoryEdit .primary')
        wait("document.querySelector('.memoryCard strong')?.textContent==='Trípode de cámara'")
        click('[data-action=archive]')
        wait("document.querySelector('.memoryEmpty')")
        click('[data-scope=archived]')
        click('[data-action=archive]')
        wait("document.querySelector('.memoryEmpty')")
        server.terminate();server.wait(timeout=8)
        server=start()
        page.reload()
        wait('p.runs[0].events.length>0')
        click('#openMemory')
        wait("document.querySelectorAll('.memoryCard').length===4")
        page.set_viewport_size(dict(width=375,height=812))
        assert page.evaluate('modal.scrollWidth<=modal.clientWidth')
        shot('movil')
        page.set_viewport_size(dict(width=1320,height=900))
        click('form [aria-label="Cerrar"]')
        page.locator('aside .contact').filter(has_text='Ana').click()
        fill('#draft','Plan de cámara')
        click('#runTask')
        click('#memoryConfig summary')
        click('#previewMemory')
        wait("document.querySelector('#memoryPreview').textContent.includes('trípode')")
        assert 'inventario' not in page.inner_text('#memoryPreview')
        shot('prevision')
        finish()
        assert page.evaluate('p.runs[1].searches===1&&p.runs[1].calls===2')
        click('aside [onclick="taskList()"]')
        click('.runItem .grow')
        shot('seguimiento')
        assert 'programación exterior' in page.inner_text('#runDetail')
        click('form [aria-label="Cerrar"]')
        fill('#draft','Cámara')
        click('footer .provider')
        page.check('#quickMemory')
        wait("document.querySelector('form pre').textContent.includes('trípode')")
        click('form .primary')
        wait("document.querySelector('#log').textContent.includes('Respuesta puntual con memoria')")
        fill('#draft','Prueba desactivada')
        click('#runTask')
        page.select_option('[name=memoryMode]','off')
        finish()
        click('#openMemory')
        wait("document.querySelectorAll('.memoryCard').length===5")
        assert 'No retener' not in page.inner_text('#memoryList')
        fill('#memoryQuery','inventario')
        wait("document.querySelectorAll('.memoryCard').length===1")
        click('[data-action=share]')
        wait("document.querySelector('.memoryCard .sharedNote')")
        click('[data-action=delete]')
        wait("document.querySelector('.memoryEmpty')")
        click('form [aria-label="Cerrar"]')
        page.get_by_text('Guardar en memoria',exact=True).click()
        assert page.input_value('#memoryEdit [name=owner]')=='3'
        assert not page.is_checked('#memoryEdit [name=shared]')
        assert page.input_value('#memoryEdit [name=body]')=='Respuesta puntual con memoria'
        click('#memoryEdit .primary')
        wait("document.querySelector('#memoryList')?.textContent.includes('Respuesta puntual con memoria')")
        click('form [aria-label="Cerrar"]')
        page.evaluate("create('Segundo',false,'Otro proyecto','Lucas','codex')")
        click('#openMemory')
        wait("document.querySelector('.memoryEmpty')")
        assert not errors,errors
        print('OK · Resúmenes, notas, filtros, edición, archivo, reinicio, recuperación entre modelos, uso puntual, controles y móvil')
        browser.close()
    except Exception:
        print(errors,flush=True)
        shot('error')
        raise
    finally:
        server.terminate();server.wait(timeout=8)
