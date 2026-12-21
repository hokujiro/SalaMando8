import os
from pathlib import Path
from playwright.sync_api import sync_playwright
import tempfile
with sync_playwright() as pw,tempfile.TemporaryDirectory() as tmp:
 b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM'))
 page=b.new_page(viewport=dict(width=1280,height=820))
 page.set_default_timeout(2200)
 errors=[]
 page.on('pageerror',lambda e: errors.append(str(e)))
 page.goto(Path('index.html').resolve().as_uri())
 click=lambda t:page.get_by_text(t,exact=True).first.click()
 fill=lambda k,v:page.fill('[name='+k+']',v)
 page.locator('aside button').filter(has_text='LUZ').click()
 page.fill('#draft','¿Qué cambiarías en la primera pantalla para que se entienda cómo empezar?')
 click('Enviar ↑')
 page.screenshot(path='escritorio.png')
 page.set_viewport_size(dict(width=390,height=844))
 page.screenshot(path='movil.png')
 assert page.evaluate('document.documentElement.scrollWidth')==390
 page.locator('.bubble button').click()
 assert 'Experiencia' in page.input_value('[readonly]') and 'Tommy' not in page.input_value('[readonly]')
 fill('answer','Respuesta de prueba');click('Guardar')
 def action(t):
    page.click('[aria-label=Acciones]');click(t)
 action('＋ Encargo');fill('title','Revisar inicio');fill('proof','<img src=x> [link](https://test)');click('Guardar')
 with page.expect_download() as dl:action('Exportar Markdown')
 md=dl.value.path().read_text()
 assert 'Revisar inicio' in md and '<img' not in md and '](https' not in md and 'primera pantalla' not in md
 page.click('header button');fill('name','Brisa');click('Guardar')
 page.locator('aside button').filter(has_text='Tommy').click()
 action('Añadir perfil');fill('name','Sol');fill('role','Arte');click('Guardar')
 click('←');page.locator('aside button').filter(has_text='Sol').click()
 click('Editar perfil');fill('role','Diseño');click('Guardar')
 page.reload()
 assert 'Diseño' in page.inner_text('body') and 'LUZ' not in page.inner_text('body')
 page.select_option('#projects',index=0);page.locator('aside button').filter(has_text='LUZ').click()
 assert 'Respuesta de prueba' in page.inner_text('#log') and 'Revisar inicio' in page.inner_text('article')
 assert not errors,errors
 print('OK Chromium',b.version,'file:// | móvil, intercambio manual, encargo, Markdown, alta, edición, recarga y separación')
 b.close()
