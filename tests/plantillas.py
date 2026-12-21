"""Prueba las plantillas en Chromium con datos efímeros y sin consultar modelos."""
import json
import os
import subprocess
import tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright

base=Path(__file__).resolve().parents[1]
tmp=tempfile.TemporaryDirectory()
env=dict(os.environ,SALA_DATA_DIR=tmp.name,BROWSER='/usr/bin/true',SALA_PORT='48735',PATH=str(base/'tests')+':'+os.environ['PATH'])
server=subprocess.Popen(['./Abrir.command'],cwd=base,env=env,stdout=subprocess.PIPE)
try:
    url=server.stdout.readline().decode().strip()
    assert url.endswith(':48735')
    with sync_playwright() as pw:
        browser=pw.chromium.launch(executable_path=os.getenv('CHROMIUM'))
        page=browser.new_page(viewport=dict(width=1344,height=900))
        page.set_default_timeout(3700)
        errors=[];sent=[]
        page.on('pageerror',lambda exc:errors.append(str(exc)))
        page.on('request',lambda r:sent.append(r.url) if r.method=='POST' else None)
        page.goto(url)
        def click(s):page.click(s)
        def chart():click('aside [aria-label="Editar organigrama"]')
        def closechart():click('#chart [aria-label=Cerrar]')
        def save():click('form .primary')
        def write(k,v):page.fill('form [name='+k+']',v)
        def choose(k,v):page.select_option('form [name='+k+']',v)
        def agent(name):page.locator('aside .contact').filter(has_text=name).first.click()
        def info():return page.evaluate('JSON.parse(localStorage.getItem(prefix+id))')
        # Un organigrama con huecos, responsables en distintas ramas y contexto privado.
        page.evaluate("""()=>{
          const a=p.people[4]
          p.people[2].retired='archive';p.people[2].status='Archivado'
          p.people[6].retired='delete';p.people[6].status='Eliminado'
          p.people[7].boss='4';p.people[8].boss='0'
          p.people[3].name='Ada';p.people[3].role='Producción'
          p.people[3].status='En pausa'
          p.idea='ORIGEN idea';p.teamDraft='ORIGEN borrador'
          p.people[primary(p)].messages.push({body:'ORIGEN coordinación',at:10})
          a.draft='ORIGEN texto';a.orders=[{body:'ORIGEN directriz'}]
          a.messages.push({body:'ORIGEN mensaje',at:2,provider:true,usage:{total:666}})
          p.profiles={
            [a.memberId]:{model:'sonnet',engine:'claude',style:'ORIGEN estilo',skillId:'design',
              skills:[{key:'ORIGEN clave',name:'Encuadre',body:'# Escala de planos'}]},
            [p.people[3].memberId]:{engine:'codex',model:'modelo-jefe',skillId:'lead'},
            [p.people[2].memberId]:{skills:[{name:'ORIGEN archivo',body:'ORIGEN privado'}]}
          }
          p.posts=[{body:'ORIGEN anuncio',at:1}]
          p.jobs.push({title:'ORIGEN objetivo',owner:4,state:'En cola'})
          p.rooms=[{members:[3,4],messages:[{body:'ORIGEN hilo',at:1}]}]
          p.runs=[{title:'ORIGEN ejecución',at:2,done:true,roots:[4],agents:[{id:4,provider:'claude'}],
            events:[{kind:'report',agent:4,to:3,body:'ORIGEN entrega',summary:'ORIGEN memoria',at:5}]}]
          save();view()
        }""")
        source=info()
        chart()
        click('#saveTeamTemplate')
        assert 'ORIGEN' not in page.inner_text('form')
        write('name','Productora')
        save()
        saved=page.evaluate('teamTemplates()[0]')
        assert saved['lead']==0 and len(saved['agents'])==5
        raw=json.dumps(saved)
        assert not any(word in raw for word in ('ORIGEN','messages','draft','orders','style','status','runs','usage','LUZ','Desarrollo'))
        assert page.evaluate('validateTemplate(teamTemplates()[0])')
        assert not page.evaluate('()=>{const t=teamTemplates()[0];t.agents[1].boss=3;return validateTemplate(t)}')
        click('#saveTeamTemplate');write('name',' productora ');save()
        assert 'Ya hay' in page.inner_text('#templateError')
        page.get_by_text('Cancelar',exact=True).click()
        assert source==info()
        page.evaluate("""()=>{
          const l=library();l.find(s=>s.key==='design').body='ORIGEN cambio posterior';write('library',l)
          p.profiles[p.people[4].memberId].skills[0].body='ORIGEN cambio local'
          save()
        }""")
        page.reload();click('header button')
        write('name','Nuevo rodaje');write('idea','Nueva idea')
        choose('templateId',saved['key'])
        assert not page.is_visible('#manualLead')
        assert '# Escala de planos' in page.text_content('.templatePreview')
        assert 'ORIGEN' not in page.text_content('.templatePreview')
        save()
        target=info()
        assert 'ORIGEN' not in json.dumps(target)
        assert target['idea']=='Nueva idea' and target['lead']==2
        assert [x.get('boss') for x in target['people'][2:]]==['1','2','1','3','0']
        assert all(not x['messages'] and not x['draft'] for x in target['people'])
        assert not any(target.get(key) for key in ['rooms','jobs','runs','channel','posts','votes','updates'])
        assert page.evaluate('settings(2).model')=='modelo-jefe'
        assert page.evaluate('settings(2).skillId')=='lead'
        assert page.evaluate('settings(3).engine')=='claude'
        assert page.evaluate('settings(5).engine')=='gemini'
        assert page.evaluate('settings(3).skills[0].key')!='ORIGEN clave'
        assert page.evaluate('settings(3).skills[1].name')=='Auditoría de UX'
        assert page.evaluate('totals(3).total')==0
        assert 'ORIGEN' not in page.inner_text('#log')
        agent('Tommy Tomato')
        assert 'ORIGEN' not in page.inner_text('#log')
        page.uncheck('.coordinationScope input')
        assert 'ORIGEN coordinación' in page.inner_text('#log')
        page.check('.coordinationScope input')
        page.fill('#draft','Encargo independiente')
        click('#runTask')
        data=json.loads(page.text_content('.inspect pre'))
        assert 'ORIGEN' not in str(data)
        assert all(not a['memory'] and not a['directive'] for a in data['agents'])
        assert next(a for a in data['agents'] if a['id']==3)['skills'][0]['body']=='# Escala de planos'
        page.get_by_text('Cancelar',exact=True).click()
        # Aplicación a un proyecto con homónimos, una jefatura previa y mensajes.
        click('header button');write('name','Con equipo');write('lead','Ada');save()
        agent('Ada');page.fill('#draft','Conservar el mensaje');click('#send')
        chart();click('.chartTemplates');click('[data-apply]')
        assert 'Ada (2)' in page.inner_text('.templatePreview')
        assert page.input_value('[name=leadChoice]')=='keep'
        page.get_by_text('Cancelar',exact=True).click()
        assert page.evaluate('p.people.length')==3
        click('.chartTemplates');click('[data-apply]');save()
        assert page.evaluate('p.lead===2&&parentOf(4)===3&&parentOf(6)===4')
        assert page.evaluate('p.people[2].messages[0].body')=='Conservar el mensaje'
        assert page.evaluate('p.people[3].messages.length')==0
        click('.chartTemplates');click('[data-apply]');choose('leadChoice','adopt');save()
        assert page.evaluate('p.lead===8&&parentOf(8)===1&&parentOf(9)===8')
        page.set_viewport_size(dict(width=375,height=812))
        click('.chartTemplates');click('[aria-label="Renombrar Productora"]')
        write('name','Cine');save()
        assert 'Cine' in page.inner_text('.templateLibrary')
        click('[data-create]')
        assert page.input_value('[name=templateId]')==saved['key']
        assert page.evaluate('modal.scrollWidth<=modal.clientWidth')
        write('name','Tercero');save()
        assert len(info()['people'])==7
        click('article .tools .roster');click('.chartTemplates');click('[aria-label="Eliminar plantilla Cine"]');save()
        assert page.evaluate('teamTemplates().length')==0
        page.reload()
        assert len(info()['people'])==7
        assert not errors,errors
        assert not sent,sent
        print('OK · plantilla, jerarquía, modelos, skills, aislamiento, primer encargo, equipo existente, jefatura, gestión y móvil')
        browser.close()
finally:
    server.terminate()
    server.wait()
    tmp.cleanup()
