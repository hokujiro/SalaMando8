"""Edición de personajes y almacén Rust compartido por dos vistas independientes."""
from pathlib import Path
import tempfile
import subprocess
import os
from playwright.sync_api import sync_playwright

base=Path(__file__).resolve().parents[1]
url='http://127.0.0.1:48748'

def start():
    app=subprocess.Popen(['./Abrir.command'],cwd=base,env=env,stdout=subprocess.PIPE)
    assert app.stdout.readline().decode().strip()==url
    return app

def shot(name):
    if os.getenv('SALA_CAPTURAS'):
        page.screenshot(path=str(Path(os.getenv('SALA_CAPTURAS'))/(name+'.png')))

with tempfile.TemporaryDirectory() as d,sync_playwright() as pw:
    env=dict(os.environ,BROWSER='/usr/bin/true',SALA_PORT='48748',SALA_DATA_DIR=d,PATH=d+':'+os.environ['PATH'])
    for name in ('codex','claude','gemini'):
        path=Path(d)/name
        path.write_text('#!/bin/sh\nexit 1\n')
        path.chmod(0o700)
    app=start()
    try:
        browser=pw.chromium.launch()
        page=browser.new_page(viewport=dict(width=1360,height=900))
        page.set_default_timeout(4000)
        click=page.click
        errors=[]
        page.on('pageerror',lambda e: errors.append(str(e)))
        page.on('dialog',lambda msg: msg.dismiss())
        page.goto(url)
        shot('sala')
        click('.castShortcut')
        shot('personaje')
        click('[data-part="6"]')
        click('[data-tab=eyes]')
        click('[data-part="3"]')
        click('[data-tab=mouth]')
        click('[data-part="2"]')
        click('[data-tab=extra]')
        click('[data-part="5"]')
        click('[data-tab=color]')
        click('[data-tint=color][data-value="#ff87b5"]')
        click('[data-tab=pattern]')
        click('[data-part="5"]')
        click('[data-do=random]')
        click('[data-do=undo]')
        shot('fondo')
        click('[data-do=save]')
        page.reload()
        assert page.evaluate('castFor(1).shape===6&&castFor(1).pattern===5&&castFor(1).extra===5&&castFor(1).color==="#ff87b5"')
        click('#openCharacters')
        shot('equipo')
        page.locator('#castList button').filter(has_text='LUZ').click()
        click('[data-tab=photo]')
        photo=page.locator('#castHero').screenshot()
        page.set_input_files('#castUpload',dict(name='foto.png',mimeType='image/png',buffer=photo))
        page.wait_for_selector('#castHero img')
        page.locator('#crop0').press('ArrowRight')
        click('[data-do=save]')
        assert page.evaluate('castFor(2).photo.startsWith("data:image/jpeg")&&!JSON.stringify(captureTeam()).includes("image/jpeg")')
        click('form [aria-label="Cerrar"]')
        page.evaluate('chat(3)')
        click('.editPerson')
        click('#chooseCharacter')
        click('[data-part="9"]')
        click('[data-do=save]')
        assert page.evaluate('!p.people[3].appearance')
        click('form .primary')
        assert page.evaluate('p.people[3].appearance.shape===9')
        page.set_viewport_size(dict(width=375,height=790))
        click('.castShortcut')
        for tab in ('shape','eyes','mouth','color','pattern','extra','photo'):
            click('[data-tab='+tab+']')
            assert page.evaluate('characterDialog.scrollWidth<=characterDialog.clientWidth+1'),tab
            if tab=='shape':shot('personaje-movil')
        click('[data-do=close]')
        app.terminate()
        app.wait(timeout=6)
        app=start()
        other=browser.new_page()
        other.goto(url)
        assert other.evaluate('castFor(1).shape===6&&!!castFor(2).photo&&castFor(3).shape===9')
        assert not errors,errors
        browser.close()
        print('OK · personaje, foto, perfil, aislamiento, móvil, segundo navegador y reinicio')
    finally:
        if app.poll() is None:app.terminate();app.wait(timeout=8)
