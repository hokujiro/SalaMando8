"""Simula las tres CLI en una carpeta temporal sin usar cuentas."""
import os, subprocess,tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
base=Path(__file__).resolve().parents[1]
script='''#!/usr/bin/env python3
import sys,json,time
from pathlib import Path
key=Path(sys.argv[0]).name
text=sys.stdin.read()
data=json.loads(text[text.index('{"proyecto"'):])
agent=data['perfil']
if key=='gemini':
    assert '--admin-policy' in sys.argv and Path('sala.toml').exists()
if key=='codex':
    assert '--ephemeral' in sys.argv and '--ignore-user-config' in sys.argv
if key=='claude':
    assert '--no-session-persistence' in sys.argv and '--safe-mode' in sys.argv
    assert agent['skills'][0]['body']=='Revisa el guion'
    assert sys.argv[sys.argv.index('--model')+1]=='sonnet'
    if data['objetivo']=='Segunda':
        assert agent['memory']=='Resumen claude'
        assert 'Primera' not in text
if data['objetivo']=='Detener':
    time.sleep(20)
time.sleep(.4)
actions=[dict(id=x['id'],tarea='Tarea '+x['name']) for x in data['subordinados']]
out=json.dumps(dict(respuesta='Respuesta de '+key,resumen='Resumen '+key,anuncio='Anuncio '+key,delegar=actions,
                    decision='aprobar',corregir=[],criterio='Entregas comprobadas'))
if key=='gemini':
    print(json.dumps(dict(response=out,stats=dict(models=dict(test=dict(tokens=dict(prompt=10,candidates=2,total=12)))))))
elif key=='codex':
    print(json.dumps(dict(type='item.completed',item=dict(type='agent_message',text=out))))
    print(json.dumps(dict(type='turn.completed',usage=dict(input_tokens=6,output_tokens=4))))
else:
    print(json.dumps(dict(type='result',is_error=False,result=out,usage=dict(input_tokens=2,output_tokens=1))))
'''
with tempfile.TemporaryDirectory() as d,sync_playwright() as pw:
 for name in ['claude','codex','gemini']:
    path=Path(d)/name
    path.write_text(script);path.chmod(0o700)
 env=dict(os.environ,BROWSER='/usr/bin/true',SALA_PORT='48734',SALA_DATA_DIR=d,PATH=d+':'+os.environ['PATH'])
 server=subprocess.Popen(['./Abrir.command'],cwd=base,env=env,stdout=subprocess.PIPE)
 try:
    url=server.stdout.readline().decode().strip()
    browser=pw.chromium.launch()
    p=browser.new_page(viewport=dict(width=1320,height=900));p.set_default_timeout(4300)
    errors=[]
    p.on('pageerror',lambda e:errors.append(str(e)))
    p.goto(url)
    def click(t):p.get_by_text(t,exact=True).first.click()
    def fill(k,v):p.fill('[name='+k+']',v)
    def choose(k,v):p.select_option('[name='+k+']',v)
    def agent(t):p.locator('aside .contact').filter(has_text=t).first.click()
    def launch(t):
        p.fill('#draft',t);p.click('#runTask');p.click('#launch')
    def finish():
        for _ in range(120):
            if p.evaluate('p.runs.at(-1)?.done'):break
            p.wait_for_timeout(120)
        assert p.evaluate('p.runs.at(-1)?.done'),errors
        assert not p.evaluate('p.runs.at(-1).failed'),p.evaluate('p.runs.at(-1)')
    p.click('header button');fill('name','Astro');fill('idea','Misión espacial');fill('lead','Cielo');click('Guardar')
    click('Biblioteca de skills');click('Crear skill')
    fill('name','Guion');fill('role','Cine');fill('body','Revisa el guion');click('Guardar')
    p.click('form [aria-label=Cerrar]')
    p.click('[aria-label="Añadir agente"]')
    fill('name','Paz');fill('role','Cine');choose('engine','claude');fill('model','sonnet')
    p.select_option('[name=skillId]',label='Cine · Guion');click('Guardar')
    p.click('[aria-label="Editar perfil global"]');choose('engine','gemini');p.check('#allProjects');click('Guardar')
    launch('Primera')
    assert p.locator('.pinned').is_visible()
    p.reload();finish()
    assert p.evaluate('totals(1).total===24&&totals(2).total===20&&totals(3).total===3')
    assert p.evaluate('p.rooms.length===2')
    assert 'Resumen codex' in p.inner_text('#log')
    p.locator('aside .sideRow').filter(has_text='Cielo · Paz').click()
    assert 'Resumen claude' in p.inner_text('#log') and 'Tarea Paz' in p.inner_text('#log')
    agent('Paz');launch('Segunda');finish()
    assert 'Respuesta de claude' in p.inner_text('#log')
    p.locator('aside .sideRow').filter(has_text='Equipo').click()
    assert 'Anuncio claude' in p.inner_text('#log') and 'Resumen claude' not in p.inner_text('#log')
    p.fill('#draft','Mensaje para todos');p.click('#send');assert 'Mensaje para todos' in p.inner_text('#log')
    p.click('[aria-label="Nueva conversación"]')
    for el in p.locator('form input[type=checkbox]').all():el.check()
    click('Abrir conversación');launch('Grupo');finish()
    assert all(('Respuesta de '+k) in p.inner_text('#log') for k in ['claude','gemini','codex'])
    agent('Paz');launch('Detener');p.locator('.pinned button').first.click();finish()
    assert p.evaluate('p.runs.at(-1).stopped')
    p.select_option('#projects',index=0)
    agent('IRIS')
    assert not p.evaluate('p.runs.length') and 'Misión espacial' not in p.inner_text('article')
    assert not errors,errors
    print('OK · Biblioteca, tres CLI simuladas, árbol con cierre, recarga, uso, resumen, anuncios, ronda, cancelación y aislamiento')
    browser.close()
 finally:
    server.terminate();server.wait()
