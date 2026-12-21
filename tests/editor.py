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
    def editor():
        p.click('[aria-label=Acciones]');click('Editar AGENTS.md')
        p.wait_for_selector('#finish:enabled')
    def btn(key):
        p.click('#'+key)
        if key!='finish':p.wait_for_selector('#finish:enabled')
    def value():return p.input_value('#markdown')
    def note():return p.inner_text('#feedback')
    def disk(d):return p.evaluate('d=>window.readTemp(d)',d)
    def put(d,s):p.evaluate('([d,s])=>window.writeTemp(d,s)',[d,s])
    def company(name):
        p.click('header button');p.fill('[name=name]',name);click('Guardar')
    def prepare():
        p.evaluate("""async()=>{
        const root=await navigator.storage.getDirectory()
        window.tmp=async d=>root.getDirectoryHandle(d,{create:true})
        window.readTemp=async d=>Array.from(new Uint8Array(await (await (await (await tmp(d)).getFileHandle('AGENTS.md')).getFile()).arrayBuffer()))
        window.writeTemp=async(d,s)=>{
          let w=await (await (await tmp(d)).getFileHandle('AGENTS.md',{create:true})).createWritable()
          await w.write(s);await w.close()
        }
        window.showDirectoryPicker=async()=>tmp(window.which)
        }""")
    company('Cortometraje')
    prepare()
    original='\ufeff# Equipo 🎬\r\n\r\n## Fotografía\r\nCompara luz natural y luz difusa.\r\n'
    put('rodaje',original);put('sonido','Otra empresa')
    p.evaluate("window.which='rodaje'")
    editor();btn('pick')
    assert 'Equipo 🎬' in value(),note()
    draft=value()+'\n## Dirección\nRevisar con Pilar.\n'
    p.fill('#markdown',draft)
    assert bytes(disk('rodaje'))==original.encode()
    p.screenshot(path='editor.png')
    btn('commit');assert 'comprobado' in note(),note()
    assert bytes(disk('rodaje'))==('\ufeff'+draft.replace('\n','\r\n')).encode()
    assert bytes(disk('sonido'))==b'Otra empresa'
    btn('finish');p.reload();prepare();editor()
    assert value()==draft,note()
    p.fill('#markdown','mi borrador');put('rodaje','cambio externo')
    btn('commit');assert 'Conflicto' in note() and value()=='mi borrador'
    assert bytes(disk('rodaje'))==b'cambio externo'
    p.once('dialog',lambda d:d.accept());btn('refresh')
    assert value()=='cambio externo'
    btn('finish');company('Estudio')
    p.evaluate("window.which='rodaje'")
    editor();assert not value();btn('pick');assert 'otro proyecto' in note() and not value()
    p.evaluate("window.which='sonido'")
    btn('pick');assert value()=='Otra empresa'
    btn('finish')
    p.evaluate("async()=>{await (await tmp('sonido')).removeEntry('AGENTS.md')}")
    editor();assert 'no existe' in note()
    p.fill('#markdown','nuevo');put('sonido','creado fuera')
    btn('commit');assert 'Conflicto' in note() and bytes(disk('sonido'))==b'creado fuera'
    p.once('dialog',lambda d:d.accept());btn('finish')
    p.evaluate("async()=>{await (await tmp('sonido')).removeEntry('AGENTS.md')}")
    editor();p.fill('#markdown','<img src=x> á');btn('commit')
    assert bytes(disk('sonido')).decode()=='<img src=x> á' and not p.locator('#editor img').count()
    assert bytes(disk('rodaje'))==b'cambio externo'
    p.evaluate("FileSystemHandle.prototype.requestPermission=async()=> 'denied'")
    p.fill('#markdown','conservar');btn('commit')
    assert 'Sin permiso' in note() and value()=='conservar'
    p.once('dialog',lambda d:d.accept());btn('detach');btn('finish')
    p.evaluate('window.showDirectoryPicker=undefined')
    editor();assert 'Solo borrador' in note() and not p.is_visible('#commit')
    p.fill('#markdown','copia')
    with p.expect_download() as dl:btn('downloadDraft')
    assert dl.value.path().read_text()=='copia'
    assert not errors,errors
    print('OK Chromium OPFS real en perfil efímero, selector simulado · dos carpetas, Unicode BOM CRLF, guardado y creación, IndexedDB, conflictos de edición y creación, permiso denegado simulado, desvincular y descarga sin API')
    browser.close()
finally:
 server.terminate();server.wait()
