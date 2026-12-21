import os,subprocess,http.client,json
from pathlib import Path
from playwright.sync_api import sync_playwright
base=Path(__file__).resolve().parents[1]
env=dict(os.environ,PATH=str(base/'tests')+':'+os.environ['PATH'],BROWSER='/usr/bin/true')
server=subprocess.Popen(['./Abrir.command'],cwd=base,env=env,stdout=subprocess.PIPE)
try:
 url=server.stdout.readline().decode().strip()
 assert url=='http://127.0.0.1:48731'
 with sync_playwright() as pw:
    b=pw.chromium.launch(executable_path=os.getenv('CHROMIUM'))
    p=b.new_page()
    p.set_default_timeout(3500)
    calls=[]
    p.on('request',lambda r:calls.append(r.post_data_json) if r.method=='POST' else None)
    p.goto(url)
    token=p.content().split("'X-Sala':'")[1].split("'")[0]
    for key in ['Origin','Host','X-Sala']:
        c=http.client.HTTPConnection('127.0.0.1',48731)
        headers={'Host':url[7:],'Origin':url,'X-Sala':token,'Content-Type':'application/json'}
        headers[key]='invalid'
        c.request('POST','/ask','{}',headers)
        assert c.getresponse().status==403
        c.close()
    def click(t):p.get_by_text(t,exact=True).first.click()
    def send(q,include=False):
        p.fill('#draft',q);click('Claude ↗')
        assert len(calls)==send.n
        if include:p.check('#include')
        click('Enviar a Claude')
        send.n+=1
        if q!='fallo':p.wait_for_selector('#projects:enabled')
        else:p.wait_for_selector('form small:text("no devolvió")')
        assert len(calls)==send.n
    send.n=0
    def group():p.locator('aside button').filter(has_text='Equipo').first.click()
    def member(name):
        group();click('Ver equipo')
        p.locator('.member strong').get_by_text(name,exact=True).click()
    def skill(name,body):
        click('＋ Añadir skill')
        p.locator('#skills input').last.fill(name)
        p.locator('#skills textarea').last.fill(body)
    p.set_viewport_size(dict(width=1280,height=1020))
    errors=[]
    p.on('pageerror',lambda e:errors.append(str(e)))
    def repo(folder):
        p.evaluate("""async name=>{
          const dir=await (await navigator.storage.getDirectory()).getDirectoryHandle(name,{create:true})
          const file=await dir.getFileHandle('AGENTS.md',{create:true})
          const stream=await file.createWritable()
          await stream.write('# Común privado · '+name)
          await stream.close()
          window.testFile=file
          window.showDirectoryPicker=async()=>dir
        }""",folder)
        before=p.evaluate('async()=> (await testFile.getFile()).lastModified')
        group();p.click('article .tools button:last-child');p.click('#pick')
        p.wait_for_selector('#refresh:enabled')
        assert p.input_value('#markdown')=='# Común privado · '+folder
        p.click('#refresh');p.wait_for_selector('#finish:enabled')
        assert p.input_value('#markdown')=='# Común privado · '+folder
        assert p.evaluate('async()=> (await testFile.getFile()).lastModified')==before
        p.click('#finish')
    repo('Prueba-Visual')
    member('IRIS');click('Editar perfil')
    p.fill('[name=role]','Fotografía de retrato')
    p.fill('[name=styleText]','Clara y precisa')
    skill('Revisar luz','Describe la dirección y la dureza de la luz.')
    skill('Contraste','Notas privadas de contraste')
    click('Contraste')
    p.screenshot(path='perfil.png')
    click('Vista previa y exportación del perfil')
    with p.expect_download() as dl:click('Descargar perfil.md')
    assert 'Fotografía de retrato' in dl.value.path().read_text()
    with p.expect_download() as dl:click('Descargar SKILL.md')
    assert dl.value.suggested_filename=='SKILL.md' and 'dureza' in dl.value.path().read_text()
    click('Guardar')
    p.reload();member('IRIS')
    assert 'Fotografía de retrato' in p.inner_text('.identity')
    p.fill('#draft','perfil');click('Claude ↗')
    assert 'dureza' not in p.inner_text('form pre')
    p.check('#styleOpt');p.check('#skillOpt0')
    p.screenshot(path='envio.png')
    assert 'dureza' in p.inner_text('form pre') and 'Notas privadas' not in p.inner_text('form pre')
    click('Enviar a Claude')
    assert 'Consulta en curso' in p.inner_text('.identity')
    p.wait_for_selector('#projects:enabled')
    assert 'Sin ejecución activa' in p.inner_text('.identity') and 'SIMULACIÓN Fotografía de retrato' in p.inner_text('#log')
    assert 'Notas privadas' not in str(calls)
    member('LUZ');click('Editar perfil')
    assert not p.input_value('[name=styleText]') and not p.locator('#skills input').count()
    click('Cancelar')
    member('Tommy Tomato');click('Editar perfil global')
    p.fill('[name=styleText]','Resumen ejecutivo')
    assert not p.is_checked('#allProjects')
    p.check('#allProjects');click('Guardar')
    p.click('header button');p.fill('[name=name]','Acústica');click('Guardar')
    repo('Prueba-Sonido')
    member('Tommy Tomato');click('Editar perfil global')
    assert p.input_value('[name=styleText]')=='Resumen ejecutivo'
    click('Cancelar')
    p.click('[aria-label=Acciones]');click('Añadir perfil')
    p.fill('[name=name]','IRIS');p.fill('[name=role]','Sonido');click('Guardar')
    member('IRIS');click('Editar perfil')
    assert not p.input_value('[name=styleText]') and not p.locator('#skills input').count()
    click('Cancelar');p.select_option('#projects',index=0);member('IRIS');click('Editar perfil')
    assert p.locator('#skills input').count()==2
    click('Revisar luz')
    p.locator('#skills textarea').first.fill('Nueva versión de luz')
    click('Guardar');p.reload();member('IRIS');click('Editar perfil')
    assert p.locator('#skills textarea').first.input_value()=='Nueva versión de luz'
    assert p.locator('#skills textarea').last.input_value()=='Notas privadas de contraste'
    assert not errors,errors
    print('OK SIMULACIÓN · Equipo → IRIS, dos skills, edición individual, exportación, recarga, aislamiento de homónimos, Tommy global confirmado, inicio y fin, dos raíces OPFS con relectura sin escritura, CLI comprobó JSON exacto')
    b.close()
finally:
 server.terminate();server.wait()
