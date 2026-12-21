"""Prueba del organigrama en un perfil de Chromium efímero. Sin cuentas ni red."""
from pathlib import Path
import os
from playwright.sync_api import sync_playwright

base=Path(__file__).resolve().parents[1]
with sync_playwright() as pw:
    browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM'))
    page=browser.new_page(viewport=dict(width=1440,height=960))
    page.set_default_timeout(3700)
    errors=[]
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.goto((base/'index.html').as_uri())
    def card(i):return page.locator('#org [data-person="%d"]'%i)
    def open_chart():page.click('aside [aria-label="Editar organigrama"]')
    def close_chart():page.click('#chart [aria-label=Cerrar]')
    def action(i,name):
        card(i).locator('.nodeMenu').click()
        page.locator('.nodeActions').get_by_text(name,exact=True).click()
    def choose(key,i):page.select_option('form [name='+key+']',str(i))
    def save():
        page.locator('form .primary').last.click()
        page.wait_for_selector('form',state='hidden')
    def boss(i):return page.evaluate('parentOf('+str(i)+')')
    def archived():page.locator('.chartTab').last.click()
    def add(b,name):
        card(b).locator('.nodeAdd').click()
        assert page.input_value('[name=boss]')==str(b)
        page.fill('[name=name]',name)
        page.fill('[name=role]','Guionista')
        page.fill('[name=styleText]','Brevedad')
        save()
    def agent(i):
        card(i).locator('.nodeChat').click()
        assert not page.locator('#chart').is_visible()

    open_chart()
    assert card(0).get_attribute('draggable')=='false'
    assert card(1).get_attribute('draggable')=='false'
    assert card(3).get_attribute('draggable')=='false'
    card(4).drag_to(card(5))
    assert boss(4)==5, page.inner_text('#chartHint')
    page.get_by_text('Deshacer',exact=True).click()
    assert boss(4)==3
    card(4).drag_to(card(5))
    card(5).drag_to(card(4))
    assert boss(4)==5 and boss(5)==1
    assert 'propia rama' in page.inner_text('#chartHint')
    add(5,'Sol')
    assert boss(9)==5
    agent(9)
    page.fill('#draft','Mensaje histórico')
    page.click('#send')
    page.click('[aria-label=Acciones]');page.get_by_text('＋ Encargo',exact=True).click()
    page.fill('[name=title]','Escena local')
    save()
    open_chart()
    add(9,'Mar')
    add(9,'Nube')
    action(9,'Archivar agente')
    choose('manager10',11);choose('manager11',10)
    page.click('form .primary')
    assert 'circular' in page.inner_text('#moveError')
    assert boss(10)==9 and boss(11)==9
    choose('bulk',3);choose('manager11',4);choose('jobsOwner',5)
    save()
    assert boss(10)==3 and boss(11)==4
    assert page.evaluate('p.jobs[0].owner')=='5'
    assert card(9).count()==0
    assert page.evaluate('!members().some(([i])=>i===9)')
    assert page.locator('aside .contact').filter(has_text='Sol').count()==0
    page.reload();open_chart();archived()
    page.click('.archiveRow .nodeChat')
    assert 'Mensaje histórico' in page.inner_text('#log')
    assert not page.locator('#draft').count()
    open_chart();archived()
    page.click('.archiveRow .roster');choose('boss',1);save()
    assert boss(9)==1 and boss(10)==3 and boss(11)==4
    assert page.evaluate('settings(9).style')=='Brevedad'
    action(10,'Cambiar responsable');choose('boss',9);save()
    action(9,'Eliminar agente')
    page.get_by_text('Cancelar',exact=True).click()
    assert boss(10)==9
    action(9,'Eliminar agente');choose('manager10',5);save()
    assert boss(10)==5
    assert page.evaluate('p.people[9].retired==="delete"&&!p.profiles[p.people[9].memberId]')
    assert card(9).count()==0
    archived();assert not page.locator('.archiveRow').count()
    page.locator('.chartTab').first.click()
    add(1,'Sol')
    assert boss(12)==1
    agent(12)
    assert 'Mensaje histórico' not in page.inner_text('#log')
    open_chart()
    action(3,'Archivar agente');choose('successor',2);save()
    assert boss(2)==1 and page.evaluate('p.lead')==2
    assert boss(6)==2 and boss(7)==2
    assert not page.evaluate('reportsTo(3).length')
    archived();page.click('.archiveRow .danger');save()
    assert page.evaluate('p.people[3].retired')=='delete'
    close_chart()
    page.reload()
    page.set_viewport_size(dict(width=375,height=812))
    open_chart()
    assert page.evaluate('chart.scrollWidth<=chart.clientWidth')
    action(11,'Cambiar responsable');choose('boss',2);save()
    assert boss(11)==2
    close_chart()
    page.click('header button');page.fill('[name=name]','Otro proyecto');save()
    open_chart()
    assert page.locator('#org .member').count()==2
    close_chart()
    page.select_option('#projects',index=0);open_chart()
    assert boss(11)==2 and boss(12)==1 and card(9).count()==0
    # Las versiones previas no tenían un campo de jefatura.
    close_chart()
    page.evaluate('()=>{delete p.lead;save()}')
    page.reload();open_chart()
    add(5,'Bruma')
    assert boss(13)==5
    # Arrastre táctil desde el asa en un perfil sin datos.
    page=browser.new_page(viewport=dict(width=390,height=844),has_touch=True,is_mobile=True)
    page.on('pageerror',lambda e: errors.append(str(e)))
    page.goto((base/'index.html').as_uri())
    open_chart()
    session=page.context.new_cdp_session(page)
    def center(el):
        box=el.bounding_box()
        return dict(x=box['x']+box['width']/2,y=box['y']+box['height']/2)
    start=center(card(6).locator('.grip'))
    end=center(card(7))
    for phase,points in [('touchStart',[start]),('touchMove',[end]),('touchEnd',[])]:
        session.send('Input.dispatchTouchEvent',dict(type=phase,touchPoints=points))
    assert boss(6)==7, page.inner_text('#chartHint')
    assert not errors,errors
    print('OK · arrastre con ratón y táctil, ciclos, deshacer, alta, archivo, restauración, baja definitiva, historial, jefatura, móvil y proyectos')
    browser.close()
