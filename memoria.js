// El navegador identifica proyecto y responsable. La selección de recuerdos se hace en SQLite.
const memoryKinds={aprendizaje:'Aprendizaje',decision:'Decisión',tecnologia:'Tecnología',limitacion:'Limitación',resumen:'Resumen'}
const memoryModes={team:'Personal y del equipo',private:'Solo personal',off:'Sin memoria'}
const memoryAPI=(project,action,options={})=>request('/memory',{project,action,...options})
const syncedMemory=new Set()
async function syncMemories(project,q){
 // Los encargos antiguos perdieron el vínculo con su proyecto al finalizar en el servidor.
 const keys=q.runs.filter(r=>r.persistent&&r.done&&!r.error&&!r.stopped&&!r.failed&&!r.memoryMode&&!syncedMemory.has(r.key)).map(r=>r.key)
 for(let i=0;i<keys.length;i+=80){
  const block=keys.slice(i,i+80)
  await memoryAPI(project,'import',{keys:block})
  for(const k of block)syncedMemory.add(k)
 }
}
function memoryOptions(){
 const prior=p.runs.some(r=>r.done&&!r.failed&&!r.stopped&&r.memoryMode!=='off')
 return '<div class="memoryOptions">'+field('Memoria del proyecto','memoryMode','team',Object.entries(memoryModes))+
  '<small id="memoryScope"></small><details id="memoryConfig"><summary>Búsquedas y vista previa</summary>'+
  field('Búsquedas adicionales','memorySearch',prior?2:0,[[0,'Solo selección automática'],[1,'1 búsqueda'],[2,'2 búsquedas'],[4,'4 búsquedas']])+
  '<small>Cada búsqueda que pida un agente añade una consulta al modelo. El máximo se reparte entre los participantes.</small>'+
  '<button class="inline" type="button" id="previewMemory">Ver recuerdos para este objetivo</button><div id="memoryPreview"></div></details></div>'
}
function configureMemory(payload){
 const mode=form.elements.memoryMode.value,project=id
 payload.memoryMode=mode
 payload.memorySearch=mode==='off'?0:+form.elements.memorySearch.value
 $('#memoryConfig').hidden=mode==='off'
 $('#memoryScope').textContent=mode==='off'?'Esta ejecución no leerá ni guardará recuerdos. Se conserva el historial de tareas.':
  'Cada agente recibe su último resumen y hasta tres fragmentos adicionales. '+(mode==='team'?'Puede compartir y consultar aprendizajes entre proveedores. Los resúmenes se guardan como privados.':'Solo consulta y guarda sus propios recuerdos. No publica notas para el equipo.')
 const area=$('#memoryPreview')
 area.replaceChildren()
 const btn=$('#previewMemory')
 btn.onclick=async()=>{
  if($('#launch').disabled)return
  const agents=payload.agents.filter(a=>!payload.guests?.includes(a.id)).map(a=>a.id)
  const query=payload.task
  const el=document.createElement('div')
  area.replaceChildren(el);el.textContent='Buscando…'
  try{
   await syncMemories(id,p)
   const result=await memoryAPI(project,'preview',{agents,mode,query})
   if(id!==project||!el.isConnected)return
   el.innerHTML='<small>Selección actual. Las subtareas y las búsquedas se ajustan a su propio objetivo.</small>'+agents.map(i=>{
    const {last,notes}=result[i]
    return '<b>'+nameOf(i)+'</b>'+(last?'<p>Último resumen · '+esc(last[1])+'</p>':'')+notes.map(n=>'<p>#'+n.id+' · '+(n.compartido?'Equipo':'Privado')+' · '+(n.titulo?esc(n.titulo)+' · ':'')+esc(n.texto)+'</p>').join('')+(!last&&!notes.length?'<small>Sin coincidencias</small>':'')
   }).join('')
  }catch(e){el.textContent=e.message}
 }
}
function quickRecall(i,data){
 const project=id,q=p
 const pre=$('form pre')
 pre.insertAdjacentHTML('beforebegin','<label class="check"><input type="checkbox" id="quickMemory"> Incluir recuerdos del proyecto</label><small id="quickInfo"></small>')
 const box=$('#quickMemory'),status=$('#quickInfo'),submit=$('form .primary')
 return preview=>{
  box.onchange=async()=>{
   delete data.memorySelection
   if(!box.checked){status.textContent='';preview();return}
   box.disabled=submit.disabled=true
   status.textContent='Buscando en el proyecto…'
   try{
    await syncMemories(project,q)
    const result=await memoryAPI(project,'preview',{mode:'team',agents:[i],query:data.question})
    if(!box.isConnected||id!==project)return
    const {last,notes}=result[i]
    if(last||notes.length){
     data.memorySelection={project,agent:i,last,notes}
     status.textContent='Se enviarán los fragmentos de la vista previa. Esta consulta no guarda recuerdos.'
    }else status.textContent='No hay recuerdos para esta consulta.'
   }catch(e){status.textContent=e.message;box.checked=false}
   finally{box.disabled=submit.disabled=false;if(box.isConnected)preview()}
  }
 }
}
function memoryStatus(r){
 if(!r.memoryMode)return ''
 return '<small class="memoryStatus">'+icon('memory',14)+esc(memoryModes[r.memoryMode])+(r.memorySearch?' · '+(r.searches||0)+' / '+r.memorySearch+' búsquedas':'')+'</small>'
}
function memoryLink(e,label,k){
 return '<button type="button" class="inline" onclick="memoryPage(null,['+e.ids.map(Number).join(',')+'],'+(k??'null')+')">'+icon('memory',14)+esc(label)+'</button>'
}
function memoryLog(e,names,k){
 if(e.kind==='memory_search')return ''
 const saved=e.kind==='memorized'
 const label=saved?'Guardados · '+e.ids.length+(e.shared?' · '+e.shared+' para el equipo':''):'Recuerdos usados · '+e.ids.length
 return '<div class="stepLog"><small>'+shortTime(e.at)+' · '+names(e.agent)+'</small>'+(e.query?'Búsqueda «'+esc(e.query)+'» · '+e.matches+' coincidencia'+(e.matches===1?'':'s')+' ':'')+
  (e.ids.length?memoryLink(e,label,k):'Sin coincidencias')+'</div>'
}

function memoryPage(owner=null,ids=null,back=null){
 const project=id,q=p
 const scopes={all:'Activos',team:'Del equipo',private:'Privados',archived:'Archivados'}
 const people=p.people.map((a,i)=>[i,a.name+(present(i)?'':' · Histórico')])
 let scope='all',offset=0,sequence=0,delay
 sheet('Memoria del proyecto','<div id="memoryHub"><div id="memoryMedia"></div>'+
  '<div class="memoryIntro"><div>'+icon('memory',22)+'</div><div class="grow"><b>'+esc(projectName())+'</b><small>Reutiliza decisiones y aprendizajes. Tú puedes revisar también las notas privadas de cada agente.</small></div>'+
  '<button class="primary" type="button" id="newMemory">'+icon('plus',15)+'Nuevo recuerdo</button></div>'+
  '<div id="memoryFilters" '+(ids?'hidden':'')+'><div class="memoryScopes">'+Object.entries(scopes).map(([v,label])=>'<button type="button" data-scope="'+v+'" aria-pressed="'+(v===scope)+'">'+label+'</button>').join('')+'</div>'+
  '<div class="memoryFields"><div>'+icon('search',15)+'<input type="search" id="memoryQuery" placeholder="Buscar en los recuerdos" maxlength="240" aria-label="Buscar recuerdos"></div>'+
  '<select id="memoryOwner" aria-label="Filtrar por agente"><option value="">Todos los agentes</option>'+people.map(([i,name])=>'<option value="'+i+'" '+(owner===i?'selected':'')+'>'+esc(name)+'</option>').join('')+'</select>'+
  '<select id="memoryKind" aria-label="Filtrar por tipo"><option value="">Todos los tipos</option>'+Object.entries(memoryKinds).map(([v,label])=>'<option value="'+v+'">'+label+'</option>').join('')+'</select></div></div>'+
  (ids?'<div class="memoryReturn">'+(back!=null?'<button class="inline" type="button" onclick="runDetail('+back+')">← Seguimiento</button>':'')+
    '<button class="inline" type="button" onclick="memoryPage()">Toda la memoria</button><small>Versiones actuales de los recuerdos vinculados. Los eliminados ya no se muestran.</small></div>':'')+
  '<div class="memoryMeta"><span id="memoryTotal" aria-live="polite"></span><button type="button" id="memoryReload">Actualizar</button></div>'+
  '<div id="memoryList"></div><div id="memoryPages"></div><small id="memoryError" role="alert"></small></div>')
 if(p.studio)memoryGallery($('#memoryMedia'),p.studio)
 const hub=$('#memoryHub'),list=$('#memoryList'),pages=$('#memoryPages'),error=$('#memoryError')
 const query=$('#memoryQuery'),who=$('#memoryOwner'),kind=$('#memoryKind'),total=$('#memoryTotal')
 const valid=()=>id===project&&hub.isConnected&&modal.open
 const selected=()=>who.value===''?null:+who.value
 function buildCard(item,n){
  const i=item.owner,a=q.people[i]
  const source=q.runs.findIndex(r=>r.key===item.run)
  const date=new Date(item.created).toLocaleDateString('es-ES',{day:'numeric',month:'short',year:'numeric'})
  const btn=(key,text)=>'<button type="button" data-action="'+key+'">'+text+'</button>'
  const actions=(item.archived?'':btn('pin',item.pinned?'Desfijar':'Fijar')+
    (i?btn('share',item.shared?'Hacer privado':'Compartir'):'')+btn('edit','Editar'))+
    btn('archive',item.archived?'Restaurar':'Archivar')+btn('delete','Eliminar')
  return '<div class="memoryCard" data-row="'+n+'"><div class="memoryWho">'+(a?avatar(a):'')+
   '<span class="grow"><b>'+esc(a?.name||'Agente anterior')+'</b><small>'+esc(date)+' · #'+item.id+(item.version>1?' · v'+item.version:'')+'</small></span>'+
   '<div class="memoryBadges">'+(item.archived?'<span>Archivado</span>':item.pinned?'<span class="fixedNote">'+icon('save',12)+'Fijado</span>':'')+
   '<span class="kind">'+memoryKinds[item.kind]+'</span><span class="'+(item.shared?'sharedNote':'personalNote')+'">'+(item.shared?'Equipo':'Privado')+'</span></div></div>'+
   (item.title?'<strong>'+esc(item.title)+'</strong>':'')+'<p>'+esc(item.body)+'</p>'+
   '<div class="memoryActions">'+(source>=0?'<button type="button" class="memorySource" data-action="source" title="'+esc(q.runs[source].title)+'">'+icon('tasks',14)+'Ver tarea</button>':'<small>Nota manual</small>')+
   '<div>'+actions+'</div></div></div>'
 }
 async function loadPage(reset=false){
  if(reset)offset=0
  clearTimeout(delay)
  const token=++sequence
  error.textContent='';total.textContent='Buscando…'
  try{
   await syncMemories(project,q)
   if(!valid()||sequence!==token)return
   const response=await memoryAPI(project,'list',{scope,ids,offset,owner:selected(),query:query.value,kind:kind.value})
   if(!valid()||sequence!==token)return
   if(offset&&offset>=response.total){offset=Math.max(0,offset-30);return loadPage()}
   total.textContent=response.total+' '+(response.total===1?'recuerdo':'recuerdos')+(scope==='archived'?' · Fuera del contexto':'')
   pages.innerHTML=(offset?'<button type="button" id="memPrev">← Anterior</button>':'')+(offset+30<response.total?'<button type="button" id="memNext">Siguiente →</button>':'')
   if($('#memPrev'))$('#memPrev').onclick=()=>{offset-=30;loadPage()}
   if($('#memNext'))$('#memNext').onclick=()=>{offset+=30;loadPage()}
   const empty=ids?'Los recuerdos vinculados se eliminaron.':scope!=='all'||kind.value||query.value||selected()!=null?'Prueba con otros filtros o busca en todos los agentes.':'Al completar un encargo verás aquí sus resúmenes y aprendizajes. También puedes añadir una nota para tu equipo.'
   list.innerHTML=response.items.map(buildCard).join('')||'<div class="memoryEmpty">'+icon('memory',30)+'<b>Sin recuerdos en esta vista</b><small>'+empty+'</small></div>'
   list.scrollTop=0
   list.onclick=async e=>{
    const b=e.target.closest('button[data-action]')
    if(!b||!valid())return
    const item=response.items[+b.closest('[data-row]').dataset.row],action=b.dataset.action
    if(action==='edit')return memoryEdit(item,loadPage)
    if(action==='source')return runDetail(q.runs.findIndex(r=>r.key===item.run))
    const remove=action==='delete'
    if(remove&&!confirm('¿Eliminar este recuerdo de la memoria? Dejará de usarse. El informe y los chats originales se conservan.'))return
    if(action==='share'&&!item.shared&&!confirm('¿Compartir este recuerdo con todo el proyecto? Podrá llegar a otros proveedores en futuras consultas.'))return
    const draft=memoryDraft(item)
    const flag={archive:'archived',share:'shared',pin:'pinned'}[action]
    if(flag)draft[flag]=!draft[flag]
    b.disabled=true
    const top=list.scrollTop
    try{
     await memoryAPI(project,remove?'delete':'update',draft)
     if(valid()){await loadPage();list.scrollTop=top}
    }catch(err){error.textContent=err.message;b.disabled=false}
   }
  }catch(err){total.textContent='';error.textContent=err.message}
 }
 $('#memoryReload').onclick=()=>loadPage()
 $('#newMemory').onclick=()=>memoryEdit(null,()=>{ids=null;$('#memoryFilters').hidden=false;hub.querySelector('.memoryReturn')?.remove()
  who.value=kind.value=query.value='';hub.querySelector('[data-scope=all]').click()},selected())
 for(const b of hub.querySelectorAll('[data-scope]'))b.onclick=()=>{
  scope=b.dataset.scope
  for(const other of hub.querySelectorAll('[data-scope]'))other.setAttribute('aria-pressed',String(other===b))
  loadPage(true)
 }
 query.oninput=()=>{clearTimeout(delay);delay=setTimeout(()=>loadPage(true),150)}
 who.onchange=kind.onchange=()=>loadPage(true)
 loadPage()
}
function memoryDraft(item){
 return {id:item.id,version:item.version,title:item.title,body:item.body,
         shared:!!item.shared,pinned:!!item.pinned,archived:!!item.archived}
}
function rememberResponse(index){
 const message=p.people[current]?.messages[index]
 if(!message?.provider||!present(current))return
 memoryEdit(null,()=>memoryPage(current),current,message.body)
}
function memoryEdit(item,done,owner=null,initial=''){
 const project=id
 const dlg=document.createElement('dialog')
 dlg.id='memoryEdit'
 const people=members()
 const start=people.some(([i])=>i===owner)?owner:0
 dlg.innerHTML='<form><div class="memoryWho"><h2 class="grow">'+(item?'Editar recuerdo':'Nuevo recuerdo')+'</h2><button type="button" class="icon" aria-label="Cerrar">'+icon('close')+'</button></div>'+
  (item?'<small>'+esc(p.people[item.owner]?.name)+' · '+memoryKinds[item.kind]+'</small>':
   '<div class="memColumns">'+field('Responsable','owner',start,people)+field('Tipo','kind','aprendizaje',Object.entries(memoryKinds).slice(0,-1))+'</div>')+
  field('Título','title',item?.title||'',null,false,true)+field('Contenido','body',item?.body||initial.slice(0,1500),null,true)+
  (initial?'<small>Conserva solo lo útil para otras tareas.'+(initial.length>1500?' Se han incluido los primeros 1500 caracteres.':'')+'</small>':'')+
  '<label class="check"><input type="checkbox" name="shared" '+((item?item.shared:!start)?'checked':'')+'> Compartir con todo el proyecto</label>'+
  '<label class="check"><input type="checkbox" name="pinned" '+(item?.pinned?'checked':'')+'> Fijar para dar prioridad en el contexto</label>'+
  '<small id="noteScope"></small><small role="alert"></small><div class="row"><button type="button">Cancelar</button><button class="primary grow">Guardar recuerdo</button></div></form>'
 document.body.append(dlg)
 const f=dlg.querySelector('form'),fields=f.elements
 for(const b of f.querySelectorAll('button[type=button]'))b.onclick=()=>dlg.close()
 dlg.onclose=()=>dlg.remove()
 fields.body.rows=5;fields.body.maxLength=1500
 const update=()=>{
  const i=item?item.owner:+fields.owner.value
  fields.shared.disabled=i===0
  if(!i)fields.shared.checked=true
  $('#noteScope').textContent=fields.shared.checked?'Los agentes del proyecto podrán usarlo, incluso desde otros proveedores.':'Solo el responsable podrá recuperarlo en sus tareas. Dirección puede gestionarlo.'
 }
 if(fields.owner)fields.owner.onchange=()=>{fields.shared.checked=false;update()}
 fields.shared.onchange=update;update()
 f.onsubmit=async e=>{
  e.preventDefault()
  const draft=item?memoryDraft(item):{owner:+fields.owner.value,kind:fields.kind.value}
  Object.assign(draft,{title:fields.title.value.trim(),body:fields.body.value.trim(),shared:fields.shared.checked,pinned:fields.pinned.checked})
  if(!draft.body){fields.body.focus();return}
  const submit=f.querySelector('.primary')
  submit.disabled=true
  try{
   await memoryAPI(project,item?'update':'create',draft)
   dlg.close()
   if(project===id&&(initial||$('#memoryHub')))done()
  }catch(err){f.querySelector('[role=alert]').textContent=err.message;submit.disabled=false}
 }
 dlg.showModal()
}
