import os, subprocess
from pathlib import Path
from playwright.sync_api import sync_playwright
base=Path(__file__).resolve().parents[1]
server=subprocess.Popen(['./Abrir.command'],cwd=base,env=dict(os.environ,BROWSER='/usr/bin/true'),stdout=subprocess.PIPE)
try:
 url=server.stdout.readline().decode().strip()
 assert url=='http://127.0.0.1:48731'
 with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM'))
    p=browser.new_page(viewport={'width':1280,'height':950})
    p.set_default_timeout(3000)
    errors=[]
    p.on('pageerror',lambda e:errors.append(str(e)))
    p.goto(url)
    def click(t):p.get_by_text(t,exact=True).first.click()
    def org():
        p.locator('aside button').filter(has_text='Equipo').first.click()
        click('Ver equipo')
    def select(t):p.locator('.member strong').get_by_text(t,exact=True).click()
    org()
    assert p.locator('.member').count()==9
    assert 'Reporta a Pilar' in p.inner_text('#org') and 'Reporta a Tommy Tomato' in p.inner_text('#org')
    p.screenshot(path='organigrama.png')
    with p.expect_download() as dl:click('Exportar equipo en Markdown')
    md=dl.value.path().read_text()
    assert 'IRIS' in md and 'Reporta a Tommy Tomato' in md and 'Fotografía' in md
    select('IRIS')
    assert 'Rol · Fotografía' in p.inner_text('.identity') and 'Proyecto · Plano' in p.inner_text('.identity')
    p.fill('#draft','Compara luz natural y luz difusa para el retrato.')
    p.click('#send')
    p.click('[aria-label=Acciones]');click('＋ Encargo')
    p.fill('[name=title]','Iluminación del retrato');p.fill('[name=progress]','Dos alternativas para revisar')
    p.select_option('[name=state]','En curso');click('Guardar')
    p.reload()
    p.set_viewport_size({'width':375,'height':812})
    org()
    assert p.locator('dialog[open]').evaluate('d=>d.scrollWidth<=d.clientWidth')
    select('IRIS')
    assert 'Compara luz' in p.inner_text('#log') and 'Fotografía' in p.inner_text('.identity')
    assert p.evaluate('document.documentElement.scrollWidth')==375
    p.screenshot(path='cabecera.png')
    p.click('header button');p.fill('[name=name]','Brisa');click('Guardar')
    org()
    assert p.locator('.member').count()==2 and 'IRIS' not in p.inner_text('#org')
    select('Tommy Tomato')
    assert 'Brisa' in p.inner_text('.identity') and 'Compara luz' not in p.inner_text('main')
    p.select_option('#projects',index=0)
    p.evaluate("""()=>{const key='sala-v1-'+document.querySelector('#projects').value
    const data=JSON.parse(localStorage.getItem(key))
    data.people[5].boss='2';data.people[2].boss='5';data.people[3].boss='77';delete data.people[4].boss
    localStorage.setItem(key,JSON.stringify(data))}""")
    p.reload();org()
    assert p.locator('.member').count()==9 and 'Revisar ciclo' in p.inner_text('#org') and 'Responsable no encontrado' in p.inner_text('#org')
    select('LUZ');click('Editar perfil')
    p.select_option('[name=boss]','0');click('Guardar')
    assert not errors,errors
    print('OK Abrir.command · organigrama de tres niveles, exportación, chat IRIS, rol y proyecto, 375 px, recarga, Brisa aislada, ciclo, responsable inválido o ausente y edición')
    browser.close()
finally:
 server.terminate();server.wait()
