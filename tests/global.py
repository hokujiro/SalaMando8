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
    def agent(t):p.locator('aside button').filter(has_text=t).first.click()
    def group():agent('Equipo')
    def save():click('Guardar')
    def new(name):
        p.click('header button');p.fill('[name=name]',name);save()
    def local(s):p.fill('#draft',s);p.click('#send')
    def target(k):p.select_option('[aria-label="Proyecto de este encargo"]',index=k)
    p.set_viewport_size(dict(width=1250,height=930))
    # Fixture with old reserved coordinator and an unrelated namesake
    p.evaluate("""()=>{
      const k='sala-v1-'+document.querySelector('#projects').value
      const q=JSON.parse(localStorage.getItem(k))
      q.people[1]={name:'Tommy Tomato',role:'Coordinación general',boss:'0',status:'Activo',messages:[{body:'Legado de cámara',time:'1/1/2025, 10:00:00'}],draft:''}
      q.people.push({...q.people[1],role:'Diseño',messages:[{body:'Privado homónimo',time:'2/1/2025, 10:00:00'}]})
      localStorage.setItem(k,JSON.stringify(q))
    }""")
    p.reload()
    assert 'Legado de cámara' in p.inner_text('#log') and 'Privado homónimo' not in p.inner_text('#log')
    p.locator('aside button').filter(has_text='Diseño').click()
    assert 'Privado homónimo' in p.inner_text('#log')
    click('Editar perfil');p.fill('[name=name]','TRAZO');save()
    agent('Tommy Tomato')
    local('Revisa las dos opciones de encuadre.')
    send('privado A')
    new('Brisa')
    assert 'privado A' in p.inner_text('#log')
    send('privado B')
    assert calls[-1]==dict(role='Coordinación global',history=[],question='privado B',project='Brisa')
    local('Organiza la revisión de sonido.')
    target(0)
    send('¿Qué conviene revisar antes del rodaje?',True)
    assert calls[-1]['history'][0]=='privado A' and 'privado B' not in str(calls[-1])
    target(1)
    click('Asignar encargo')
    p.select_option('[name=destination]',index=0)
    p.select_option('[name=owner]','5')
    p.fill('[name=title]','Comparar dos encuadres para la apertura')
    p.select_option('[name=state]','En curso');save()
    assert 'IRIS' in p.inner_text('.identity') and 'Comparar dos' in p.inner_text('.pinned')
    assert 'privado B' not in p.inner_text('article')
    p.fill('#draft','Dato reservado IRIS');click('Claude ↗')
    assert not p.is_checked('#publishState')
    p.check('#publishState');p.select_option('#publicJob','0');click('Enviar a Claude')
    p.wait_for_selector('#projects:enabled')
    group()
    assert 'Simulación · CLI' in p.inner_text('#log') and 'Dato reservado' not in p.inner_text('#log')
    assert 'privado A' not in p.inner_text('#log')
    p.fill('#draft','Preparé dos alternativas. Falta revisar el horizonte del segundo encuadre.')
    p.click('[aria-label=Mencionar]');p.select_option('[name=from]','5')
    assert p.input_value('[name=recipient]')=='sala:tommy'
    save()
    p.screenshot(path='grupo.png')
    before=len(calls)
    p.locator('.mention').last.click()
    assert 'Coordinación global' in p.inner_text('.identity') and len(calls)==before
    assert p.locator('#log').inner_text().count('Legado de cámara')==1
    p.reload()
    assert p.inner_text('#log').count('Legado de cámara')==1
    assert 'Privado homónimo' not in p.inner_text('#log')
    assert 'Plano · ejemplo' in p.locator('#log .bubble').last.inner_text()
    p.screenshot(path='tommy.png')
    target(1)
    assert p.locator('.pinned').count()==0
    group();assert 'Preparé' not in p.inner_text('#log') and 'Simulación · CLI' not in p.inner_text('#log')
    p.locator('article .tools button').last.click()
    assert 'Brisa' in p.inner_text('#proj')
    p.click('#finish');p.select_option('#projects',index=0);group()
    p.locator('article .tools button').last.click()
    assert 'Plano' in p.inner_text('#proj')
    print('OK SIMULACIÓN · Tommy único y legado sin duplicación, homónimo aislado, contexto por destino, encargo desde Brisa a IRIS de otro proyecto, Equipo y @ por ID, editor por proyecto, registro voluntario sin texto privado')
    b.close()
finally:
 server.terminate();server.wait()
