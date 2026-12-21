// La carpeta y sus permisos pertenecen al proyecto, incluso para el perfil global.
const grantsLabels={read:'Leer',write:'Editar',command:'Comandos',test:'Pruebas',git:'Git',commit:'Commit'}
const folderIcon=()=>icon('folder',18)
const folderLink=()=>'<button class="sideRow" onclick="workspaceEditor()" id="openWorkspace">'+folderIcon()+'Carpeta y permisos</button>'
const accessSummary=rights=>rights.map(key=>grantsLabels[key]).join(' · ')
const recipeLines=value=>value.split('\n').map(s=>s.trim()).filter(Boolean)
async function workspaceEditor(focus){
 if(!linked)return alert('Abre Sala con Abrir.command para vincular una carpeta.')
 const project=id
 sheet('Carpeta y permisos','<div id="folderBox">Consultando la carpeta del proyecto…</div>')
 const el=$('#folderBox')
 let cfg
 try{cfg=await request('/workspace',{project})}
 catch(error){el.textContent=error.message;return}
 if(!el.isConnected||id!==project)return
 const people=members().filter(([i])=>i>0)
 const rightKeys=Object.keys(grantsLabels)
 const previous=cfg.root
 const row=i=>{
  const name=nameOf(i)
  const cells=rightKeys.map(key=>'<label class="cap"><input type="checkbox" value="'+key+'" aria-label="'+name+' · '+grantsLabels[key]+'" '+(cfg.grants[i]?.includes(key)?'checked':'')+'><span>'+grantsLabels[key]+'</span></label>').join('')
  return '<div class="grantRow '+(focus===i?'focusAgent':'')+'" data-member="'+i+'"><div class="row">'+avatar(p.people[i])+'<div class="grow">'+name+'<small>'+esc(p.people[i].role)+'</small></div></div>'+cells+'</div>'
 }
 el.innerHTML='<div class="folderHeader"><span>'+folderIcon()+'</span><div class="grow"><b>'+esc(projectName())+'</b><small>'+(previous?(cfg.git?'Repositorio Git vinculado':'Carpeta vinculada'):'Sin carpeta vinculada')+'</small></div>'+(previous?'<button type="button" class="inline" id="unlinkFolder">Desvincular</button>':'')+'</div>'+
  '<div class="row folderInput"><input class="grow" id="folderPath" aria-label="Ruta de trabajo" placeholder="/Users/…/Mi proyecto" maxlength="4095" value="'+esc(previous)+'"><button class="roster" type="button" id="pickFolder">Elegir carpeta…</button></div>'+
  '<small>Los agentes reciben copias independientes. Revisa y aplica cada archivo desde Tareas. La carpeta original permanece intacta hasta entonces.</small>'+
  '<div class="miniTitle">Acceso por agente <button type="button" class="inline" id="clearGrants">Quitar todos</button></div>'+
  '<div class="grantGrid"><div class="grantRow grantHead"><b>Agente</b>'+Object.values(grantsLabels).map(x=>'<span>'+x+'</span>').join('')+'</div>'+people.map(([i])=>row(i)).join('')+'</div>'+
  '<small>Leer permite compartir contenido con el modelo. Editar permite crear y cambiar archivos. Git permite consultar estado, diferencias e historial en una rama privada. Commit permite guardar cambios en ella.</small>'+
  '<details id="recipes"><summary>Comandos y pruebas permitidos</summary><small>Una orden exacta por línea, sin operadores de shell. Solo añade órdenes de confianza. Se ejecutan sin red en una copia desechable y el modelo recibe la salida.</small>'+
  '<div class="recipeGrid"><label>Comandos<textarea id="commands" rows="3" placeholder="ls -la" spellcheck="false">'+esc(cfg.commands.join('\n'))+'</textarea></label>'+
  '<label>Pruebas<textarea id="tests" rows="3" placeholder="python3 -m unittest discover" spellcheck="false">'+esc(cfg.tests.join('\n'))+'</textarea></label></div>'+
  '<div class="row exampleRecipes">'+['ls -la','python3 -m unittest discover -s tests','npm test','node --test'].map((s,k)=>'<button type="button" data-add="'+(k?'tests':'commands')+'">'+s+'</button>').join('')+'</div></details>'+
  '<div role="alert" id="folderError"></div><div class="row folderActions"><button type="button" onclick="modal.close()">Cancelar</button><button type="button" id="saveFolder" class="primary">Guardar permisos</button></div>'
 const input=$('#folderPath'),error=$('#folderError'),picker=$('#pickFolder'),submit=$('#saveFolder')
 const rows=[...el.querySelectorAll('[data-member]')]
 $('#clearGrants').onclick=()=>rows.forEach(row=>row.querySelectorAll('input').forEach(box=>box.checked=false))
 for(const row of rows)row.onchange=e=>{
  const set=(name,value)=>row.querySelector('[value="'+name+'"]').checked=value
  const {value,checked}=e.target
  if(checked){
   set('read',true)
   if(value==='commit'){set('write',true);set('git',true)}
   if(['command','test'].includes(value))$('#recipes').open=true
  }else if(value==='read')rightKeys.forEach(k=>set(k,false))
  else if(['write','git'].includes(value))set('commit',false)
 }
 for(const b of el.querySelectorAll('[data-add]'))b.onclick=()=>{
  const area=$('#'+b.dataset.add)
  area.value=[...new Set([...recipeLines(area.value),b.textContent])].join('\n')
 }
 picker.onclick=async()=>{
  picker.disabled=true;error.textContent=''
  try{
   const chosen=await request('/folder',{})
   if(chosen.root)input.value=chosen.root
  }catch(e){error.textContent='Pega la ruta absoluta de la carpeta. '+e.message}
  finally{picker.disabled=false}
 }
 async function storeFolder(remove){
  if(id!==project||!el.isConnected)return
  const root=remove?'':input.value.trim()
  if(!remove&&!root){error.textContent='Elige una carpeta o pega su ruta.';return}
  if(remove&&!confirm('¿Desvincular esta carpeta y retirar todos los permisos del proyecto? Se conservarán las entregas.'))return
  const grants={}
  for(const row of rows){
   const rights=Array.from(row.querySelectorAll('input:checked'),b=>b.value)
   if(rights.length)grants[row.dataset.member]=rights
  }
  if(!remove&&previous&&root!==previous&&Object.keys(grants).length&&
     !confirm('¿Conceder los permisos seleccionados en la nueva carpeta?\n'+root))return
  const data={project,revision:cfg.revision,root,grants,commands:recipeLines($('#commands').value),tests:recipeLines($('#tests').value)}
  submit.disabled=true;error.textContent=''
  try{
   const result=await request('/workspace',data)
   const q=stored(catalog.find(c=>c.key===project))
   if(result.root)q.workspace=result
   else delete q.workspace
   if(project===id){save();if(el.isConnected)modal.close();view()}
   else write(project,q)
  }catch(e){error.textContent=e.message;submit.disabled=false}
 }
 submit.onclick=()=>storeFolder(false)
 if(previous)$('#unlinkFolder').onclick=()=>storeFolder(true)
 if(focus)el.querySelector('.focusAgent')?.scrollIntoView({block:'nearest'})
}
function workspaceLaunch(meeting){
 const w=p.workspace
 if(meeting||!w?.root)return ''
 return '<div class="workspaceLaunch"><label class="check"><input type="checkbox" id="useFolder" checked> Usar carpeta de trabajo</label><small>'+esc(w.root)+'</small><div id="accessPreview"></div><label id="toolCap">Operaciones por agente<select name="toolLimit">'+[1,4,8,12,16,24].map(n=>'<option '+(n===8?'selected':'')+'>'+n+'</option>').join('')+'</select></label></div>'
}
function configureTools(payload){
 delete payload.workspace;delete payload.toolLimit
 if(!$('#useFolder'))return 0
 const {grants,revision,commands,tests}=p.workspace
 const enabled=payload.agents.filter(a=>!payload.guests?.includes(a.id)&&grants[a.id]?.length&&
  (!payload.workflow||payload.workflow.steps.some(s=>s.agent===a.id)))
 const active=$('#useFolder').checked&&enabled.length>0
 $('#toolCap').hidden=!active
 $('#accessPreview').innerHTML=active?enabled.map(a=>'<small><b>'+esc(a.name)+'</b> · '+esc(accessSummary(grants[a.id]))+'</small>').join('')+
  '<small>Los modelos pueden recibir archivos y salidas. '+(payload.workflow?'Cada agente conserva su propia copia durante todo el flujo.':'Los jefes autorizados pueden leer y probar las copias de sus subordinados.')+' Tú decides qué integrar.</small>':
  '<small>'+(enabled.length?'Encargo solo de texto.':'Ningún participante tiene permisos en esta carpeta.')+'</small>'
 if(!active)return 0
 payload.workspace={revision,grants:Object.fromEntries(enabled.map(a=>[a.id,grants[a.id]])),commands,tests}
 payload.toolLimit=+form.elements.toolLimit.value
 return payload.toolLimit*enabled.length
}
const toolTitle=e=>({listar:'Listado',leer:'Lectura',buscar:'Búsqueda',escribir:'Escritura',reemplazar:'Edición',prueba:'Prueba',comando:'Comando',estado:'Git · Estado',diff:'Git · Diferencias',historial:'Git · Historial',commit:'Git · Commit'}[e.action]||'Herramienta')
function toolLog(e){
 return '<details class="toolLog '+(e.ok?'':'failedTool')+'"><summary>'+esc(toolTitle(e))+(e.delivery?' · '+nameOf(e.delivery):'')+' · '+esc(e.recipe||e.path||e.commit?.slice(0,9)||'Copia local')+(e.code!=null?' · Salida '+e.code:'')+'</summary><pre>'+esc(e.output||'Sin salida')+'</pre></details>'
}
function reviewLinks(r,k,i){
 if(!r.done)return ''
 const ids=new Set(r.events.filter(e=>e.kind==='tool'&&e.ok&&['escribir','reemplazar'].includes(e.action)).map(e=>e.agent))
 return [...ids].filter(a=>!i||a===i).map(a=>'<button type="button" class="inline reviewFiles" onclick="showDelivery('+k+','+a+')">'+folderIcon()+'Revisar cambios · '+nameOf(a)+'</button>').join('')
}
function colorPatch(text){
 return text.split('\n').map(line=>'<span class="'+(line.startsWith('+')?'plusLine':line.startsWith('-')?'minusLine':'')+'">'+esc(line)+'</span>').join('\n')
}
async function showDelivery(k,i){
 const r=p.runs[k],params={key:r.key,agent:i,project:id}
 sheet('Cambios de '+p.people[i].name,'<div id="fileDelivery">Leyendo los cambios…</div>')
 const el=$('#fileDelivery')
 try{
  const {files,root,commits}=await request('/changes',params)
  if(!el.isConnected||params.project!==id)return
  const statuses={conflict:'Conflicto · el original cambió',applied:'Aplicado',pending:'Pendiente',denied:'Carpeta o permiso no disponible'}
  el.innerHTML='<small>'+esc(root)+'</small><p>'+esc(r.title)+'</p>'+
   (r.failed||r.stopped?'<p class="folderWarning">Encargo incompleto. Revisa con cuidado antes de integrar.</p>':'')+
   (files.length?'<div class="row"><b class="grow">'+files.length+' archivo'+(files.length===1?'':'s')+'</b><button type="button" class="inline" id="patchDownload">Descargar diff</button></div>':'<p>Sin diferencias respecto al inicio.</p>')+
   (commits?'<button class="inline" type="button" id="commitsDownload">Descargar commits de Git</button>':'')+
   files.map((f,n)=>'<details class="changeFile" '+(n===0?'open':'')+'><summary>'+esc(f.path)+' · '+(f.new?'Nuevo · ':'')+statuses[f.status]+'</summary>'+
    '<pre>'+colorPatch(f.patch||'Archivo vacío')+'</pre><div class="row"><button class="inline" type="button" data-file="'+n+'">Descargar archivo</button>'+
    (f.status==='pending'?'<button type="button" class="primary" data-apply-file="'+n+'">Aplicar en la carpeta</button>':'')+'</div><small role="alert"></small></details>').join('')+
   '<button type="button" class="inline" onclick="runDetail('+k+')">← Seguimiento</button>'
  if(files.length)$('#patchDownload').onclick=()=>profileFile('entrega.diff',files.map(f=>f.patch).join(''))
  if(commits)$('#commitsDownload').onclick=()=>profileFile('commits.patch',commits)
  for(const button of el.querySelectorAll('[data-file]'))button.onclick=()=>{
   const f=files[+button.dataset.file]
   profileFile(f.path.split('/').pop(),f.content)
  }
  for(const button of el.querySelectorAll('[data-apply-file]'))button.onclick=async()=>{
   const file=files[+button.dataset.applyFile]
   if(!confirm((file.new?'¿Crear este archivo?':'¿Aplicar estos cambios al archivo original?')+'\n'+root+'/'+file.path))return
   button.disabled=true
   try{await request('/apply',{...params,path:file.path,token:file.token});await showDelivery(k,i)}
   catch(error){button.closest('details').querySelector('[role=alert]').textContent=error.message;button.disabled=false}
  }
 }catch(e){el.textContent=e.message}
}
