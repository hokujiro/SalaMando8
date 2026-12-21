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
    send('primera')
    assert 'SIMULACIÓN Coordinación global 0' in p.inner_text('#log')
    send('segunda',True)
    assert calls[-1]['history']==['primera','SIMULACIÓN Coordinación global 0']
    p.locator('aside button').filter(has_text='LUZ').click()
    send('UX')
    assert calls[-1]['history']==[] and 'primera' not in p.inner_text('#log')
    p.click('header button');p.fill('[name=name]','Brisa');click('Guardar')
    send('otra')
    assert calls[-1]['history']==[] and 'primera' in p.inner_text('#log') and calls[-1]['project']=='Brisa'
    send('fallo');click('Cerrar')
    assert p.input_value('#draft')=='fallo'
    p.reload()
    assert 'otra' in p.inner_text('#log')
    p.select_option('#projects',index=0)
    assert 'SIMULACIÓN Coordinación global 2' in p.inner_text('#log') and 'otra' in p.inner_text('#log')
    print('OK SIMULACIÓN',b.version,'Abrir.command, Host, Origin, token, 5 clics/5 POST, error, historial opcional, aislamiento y recarga')
    b.close()
finally:
 server.terminate();server.wait()
