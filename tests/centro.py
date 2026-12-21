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
    def agent(name):p.locator('aside button').filter(has_text=name).click()
    def fill(key,value):p.fill('form [name='+key+']',value)
    def pick(key,value):p.select_option('form [name='+key+']',value)
    def action(t):
        p.click('[aria-label=Acciones]');click(t)
    assert not p.locator('nav').count()
    p.set_viewport_size(dict(width=1220,height=920))
    agent('LENTE')
    action('＋ Encargo');fill('title','Encuadre de la primera escena');pick('state','En curso')
    fill('progress','Dos encuadres listos para comparar');click('Guardar')
    assert 'Dos encuadres' in p.inner_text('article')
    agent('IRIS')
    send('Compara un travelling suave con una cámara fija.')
    click('Compartir');pick('to','4');click('Guardar')
    assert len(calls)==1 and 'Equipo' in p.inner_text('article')
    p.locator('.shared button').filter(has_text='LENTE').first.click()
    assert 'Dos encuadres' in p.inner_text('article')
    click('Consultar a LENTE');assert 'SIMULACIÓN Fotografía' in p.inner_text('form')
    click('Enviar a Claude');p.wait_for_selector('#projects:enabled')
    assert 'SIMULACIÓN Realidad extendida' in p.inner_text('#log')
    click('Proponer decisión')
    fill('idea','Mantener la cámara fija');fill('reason','Conservar el horizonte durante la lectura de los subtítulos.');click('Guardar')
    p.screenshot(path='chat.png')
    click('Confirmar');click('Guardar')
    p.fill('#draft','lenta');click('Claude ↗');click('Enviar a Claude')
    assert 'Consulta en curso' in p.inner_text('article')
    click('Cambiar rumbo');fill('order','Cámara fija sin zoom');click('Guardar')
    assert p.locator('#projects').is_disabled()
    p.wait_for_selector('#projects:enabled',timeout=6000)
    assert 'Reorientada' in p.inner_text('article') and 'Respuesta anterior v1' in p.inner_text('#log')
    send.n=len(calls);send('verifica')
    assert 'Simulación · v2' in p.inner_text('#log')
    p.reload();agent('LENTE')
    assert 'Cámara fija sin zoom' in p.inner_text('article') and 'Directriz v2' in p.inner_text('article')
    agent('Equipo');assert 'SIMULACIÓN Fotografía' in p.inner_text('#log')
    p.fill('#draft','Revisar mañana');click('Publicar');click('Guardar')
    assert 'Revisar mañana' in p.inner_text('#log')
    click('Rechazar');click('Guardar');assert 'Rechazada' in p.inner_text('#log')
    p.click('header button');fill('name','Segunda');click('Guardar')
    agent('Equipo')
    assert 'cámara' not in p.inner_text('main') and 'SIMULACIÓN' not in p.inner_text('main')
    print('OK SIMULACIÓN · Abrir.command, chat único, IRIS → Equipo → LENTE, traspaso revisado, decisión en línea, cambio en vuelo v1→v2, CLI verificó directriz y contexto vacío, recarga, rechazo y separación')
    b.close()
finally:
 server.terminate();server.wait()
