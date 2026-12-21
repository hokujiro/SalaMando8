// Sala guarda el organigrama y las conversaciones en el mismo registro que las versiones anteriores.
let roomIndex=null, searchTerm='', sideHidden=false
const brands={codex:'Codex',claude:'Claude',gemini:'Gemini'}
const providerName=m=>brands[m.engine]||'Claude Code'
const count=n=>n.toLocaleString('es-ES')
const shapes={
 memory:'M3 5c4-2 6-2 9 0 3-2 6-2 9 0v15c-3-2-6-2-9 0-3-2-6-2-9 0zM12 5v15M6 9h3m-3 4h3m6-4h3m-3 4h3',
 flow:'M3 9h6v6H3z M15 3h6v6h-6z M15 15h6v6h-6z M9 12h3M15 6h-3v12h3',
 folder:'M3 19V5a1 1 0 0 1 1-1h5l3 3h8a1 1 0 0 1 1 1v11a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1zM3 10h18',
 plus:'M12 5v14M5 12h14', search:'M17 17l4 4 M18 10.5a7.5 7.5 0 1 1-15 0 7.5 7.5 0 0 1 15 0',
 team:'M16 21v-2a5 5 0 0 0-5-5H7a5 5 0 0 0-5 5v2 M13 7a4 4 0 1 1-8 0 4 4 0 0 1 8 0 M17 4q6 3.5 0 7M18 14q4 1 4 6',
 org:'M9 3h6v5H9z M3 16h6v5H3z M15 16h6v5h-6z M6 16v-4h12v4M12 8v4',
 chat:'M20 14a4 4 0 0 1-4 4H9l-5 3V7a4 4 0 0 1 4-4h8a4 4 0 0 1 4 4zM8 9h8M8 13h5',
 hash:'M10 3L6 21M18 3l-4 18M4 9h17M3 15h17',send:'M21 3L3 10l8 3 3 8zM11 13L21 3',up:'M12 20V4m-7 7 7-7 7 7',
 book:'M12 6Q8 3 2 5v14q6-2 10 1 4-3 10-1V5q-6-2-10 1v14', connector:'M9 14l6-6 M10 7l2-2a5 5 0 0 1 7 7l-2 2M14 17l-2 2a5 5 0 0 1-7-7l2-2',
 layers:'M2 7l10-5 10 5-10 5z M2 12l10 5 10-5 M2 17l10 5 10-5',
 tasks:'M9 5H5v16h14V5h-4 M9 3h6v4H9z M9 14l2 2 5-5',pen:'M4 16L17 3l4 4L8 20l-5 1z M14 6l4 4',
 close:'M6 6l12 12M6 18L18 6',right:'M9 5l7 7-7 7',arrow:'M3 12h17M14 6l6 6-6 6',
 side:'M4 4h16a1 1 0 0 1 1 1v14a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V5a1 1 0 0 1 1-1zM15 4v16',
 globe:'M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0M3 12h18 M12 3q-8 9 0 18 8-9 0-18',
 spark:'M10 3Q10 12 2 13q8 1 8 9 1-8 9-9-8-1-9-10zM19 2v6m-3-3h6',
 camera:'M3 8h18v12H3z M3 8L2 4l18-3 1 4zM6 4l3 3M12 3l3 3M3 12h18',
 save:'M6 3h12v18l-6-4-6 4z',bars:'M5 20v-6m7 6V4m7 16V9',check:'M4 12l5 5 11-11', clock:'M12 7v5l3 3M21 12a9 9 0 1 1-18 0 9 9 0 1 1 18 0'
}
const icon=(k,n=18)=>'<svg aria-hidden="true" width="'+n+'" height="'+n+'" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round"><path d="'+shapes[k]+'"/></svg>'
const ib=(k,label,fn,cls='')=>'<button type="button" class="icon '+cls+'" title="'+esc(label)+'" aria-label="'+esc(label)+'" onclick="'+fn+'">'+icon(k)+'</button>'
function portrait(i){return castArt(castFor(i))}
function avatar(a){
 const i=p.people.indexOf(a)
 return '<i class="avatar">'+(i<0?icon('team',23):portrait(i))+'</i>'
}
function landscape(){
 return `<svg class="scenery" viewBox="0 0 288 112" preserveAspectRatio="xMidYMid slice" role="img" aria-label="Atardecer en la montaña">
 <defs><linearGradient id="sky" x2="0" y2="1"><stop stop-color="#9385ef"/><stop offset=".48" stop-color="#ffb4a2"/><stop offset=".76" stop-color="#ffda91"/></linearGradient><path id="pine" d="M0 0l-4 10h2l-5 10h3l-6 12H10L4 20h3l-5-10h2z"/></defs>
 <path fill="url(#sky)" d="M0 0h288v112H0z"/><circle cx="182" cy="49" r="21" fill="#fff4c2"/>
 <path fill="#ffe1c1" opacity=".7" d="M13 25l49-2q3-5 12-4 11-12 26 1l24 2zm139 11 50-2 18-6 11 4 26 3z"/>
 <path fill="#ad7ebc" d="M0 45l38 8 19-16 7 3 31-23 26 20 7-3 31 16 14-6 25 11 16-10 7 3 45-31 22 9v85H0z"/>
 <path fill="#f6c1be" d="M67 38l28-21 25 20-19-9 6 11-17-13-7 10 1-7z"/>
 <path fill="#785fa6" d="M0 43l18-10 22 14 25 14 54-22 3 5 58 26 61-28 47-27v97H0z"/>
 <path fill="#ab87ba" d="M0 71h288v41H0z"/><path fill="#ffd7a3" d="M96 72h126l-72 3 50 2-83 2 46-3-50-1zm70 11 38-1-28 3-56 2z"/>
 <path fill="#514986" d="M0 26l59 26 30 9 58 13H0zm288 8-36 11-60 29 38 3-42 5h100z"/>
 <g fill="#302d5d"><path d="M0 50l60 21 86 22 28 19H0zm288 17-49 14-48 18-62 13h159z"/>${[0,12,23,34,41,52,59,64,78,87,111,225,230,242,253,261,274,285].map((x,i)=>'<use href="#pine" transform="translate('+x+' '+(x<150?46+x*.4:65-(x-225)*.5)+') scale('+(i%3*.25+.4)+')"/>').join('')}</g>
 <path fill="#1e2146" d="M0 74l82 12 42 13 55 4 109-25v34H0z"/><path d="M47 93l16-21 17 20z" fill="#ffac59"/><path d="M63 72l18 3 18 16-19 1z" fill="#ec6e4d"/><path d="M57 93l6-15 7 15z" fill="#462e55"/>
 <path fill="none" stroke="#443f74" stroke-width="1.3" d="M133 26q4-1 6 3 2-5 6-4m-3-9q3-1 5 2 2-4 5-3m-29 3q3 0 5 2 1-3 4-3"/>
 </svg>`
}
const standardSkills=[
 {key:'lead',name:'Planificación de proyecto',role:'Jefatura',body:'# Planificación\nSepara el objetivo en entregas verificables. Delega a cada especialista su parte y sintetiza las conclusiones, riesgos y próximo paso.'},
 {key:'tech',name:'Revisión técnica',role:'Desarrollo',body:'# Revisión técnica\nIndica supuestos, alternativas, criterio de aceptación y pruebas pendientes. Distingue lo comprobado de lo propuesto.'},
 {key:'design',name:'Auditoría de UX',role:'Diseño',body:'# Experiencia de usuario\nAnaliza el recorrido principal y los casos de error. Prioriza barreras de accesibilidad y sugiere una prueba rápida.'}
]
const library=()=>JSON.parse(archiveRead(prefix+'library')||'null')??standardSkills
const providerOptions=Object.entries(brands)
function engineFields(cfg){
 return '<div class="fields">'+field('Proveedor','engine',cfg.engine,providerOptions)+field('Modelo','model',cfg.model||'',null,false,true)+'</div>'+field('Skill de la biblioteca','skillId',cfg.skillId||'',[['','Sin skill compartida'],...library().map(s=>[s.key,s.role+' · '+s.name])],false,true)
}
function wireModels(){
 const {model,engine}=form.elements
 const picker=document.createElement('select')
 picker.id='profileModel'
 picker.setAttribute('aria-label','Modelo del agente')
 model.before(picker)
 const refresh=()=>{
  picker.innerHTML=listModels(engine.value,model.value);model.hidden=true;model.style.display='none'
 }
 picker.onchange=()=>{
  const custom=picker.value===':custom'
  model.hidden=!custom;model.style.display=custom?'':'none'
  model.value=custom?'':picker.value
  if(custom){model.placeholder='Identificador del modelo';model.focus()}
 }
 engine.onchange=()=>{model.value='';refresh()};refresh()
}
function sheet(title,content){
 form.onsubmit=e=>e.preventDefault()
 form.innerHTML='<div class="row"><h2 class="grow">'+esc(title)+'</h2>'+ib('close','Cerrar','modal.close()')+'</div>'+content
 modal.showModal();modal.scrollTop=0
}
function skillsPage(){
 sheet('Biblioteca de skills','<p>Procedimientos Markdown por rol, disponibles en todos tus proyectos. Los cambios se aplican en el siguiente encargo.</p>'+library().map((s,k)=>'<button type="button" class="item" onclick="skillEditor('+k+')">'+icon('book')+'<span class="grow">'+esc(s.name)+'<small>'+esc(s.role)+' · SKILL.md</small></span>'+icon('right')+'</button>').join('')+'<button type="button" class="primary" onclick="skillEditor()">Crear skill</button>')
}
function skillEditor(k){
 const list=library(),s=list[k]||{key:uid()}
 edit(k==null?'Crear skill':'Editar skill',field('Nombre','name',s.name)+field('Rol','role',s.role)+field('Procedimiento · SKILL.md','body',s.body,null,true)+'<div class="row"><button id="getSkill" type="button">Descargar SKILL.md</button>'+(k!=null?'<button id="dropSkill" type="button">Eliminar</button>':'')+'</div><br>',d=>{
  if(list.some(x=>x.key!==s.key&&x.name.toLowerCase()===d.name.toLowerCase())){alert('Ya existe una skill con ese nombre.');return false}
  list[k??list.length]={...s,...d};write('library',list);skillsPage();return false
 })
 form.elements.name.maxLength=70;form.elements.body.rows=8;form.elements.body.maxLength=4000
 $('#getSkill').onclick=()=>profileFile('SKILL.md',form.elements.body.value)
 if(k!=null)$('#dropSkill').onclick=()=>{if(confirm('¿Eliminar esta skill de la biblioteca y dejar de aplicarla a los agentes vinculados?')){list.splice(k,1);write('library',list);skillsPage()}}
}
function company(templateKey=''){
 if(running)return alert('Espera a que termine la consulta para cambiar de proyecto.')
 const list=teamTemplates().filter(validateTemplate)
 const picker=list.length?field('Plantilla de equipo','templateId',templateKey,[['','Sin plantilla'],...list.map(t=>[t.key,t.name])],false,true):''
 const manual=field('Nombre del jefe de proyecto (opcional)','lead','',null,false,true)+field('Proveedor de la jefatura','engine','codex',providerOptions)+
  '<small>La jefatura reporta a Tommy Tomato. Podrás añadir agentes y configurar el modelo y las skills desde el equipo.</small>'
 edit('Nuevo proyecto',(linked?'<button type="button" class="item" onclick="filmNew()">'+icon('layers')+'Delegar un proyecto en Tommy →</button>':'')+field('Nombre del proyecto','name')+field('Idea y objetivos','idea','',null,true,true)+picker+
  '<div id="manualLead">'+manual+'</div><div id="newTeamPreview"></div><br>',d=>{
  if(catalog.some(c=>c.name.toLowerCase()===d.name.toLowerCase())){alert('Ese nombre ya existe.');return false}
  const template=list.find(t=>t.key===d.templateId)
  if(d.templateId&&!currentTemplate(template))return false
  create(d.name,false,d.idea,template?'':d.lead,d.engine,template)
 })
 form.elements.idea.maxLength=3000
 if(picker){
  const select=form.elements.templateId
  select.onchange=()=>{
   const template=list.find(t=>t.key===select.value)
   $('#manualLead').hidden=!!template
   $('#newTeamPreview').innerHTML=template?templatePreview(template,undefined,'Pilar'):''
  }
  select.onchange()
 }
 modal.scrollTop=0
}
function projectDetails(){
 edit('Detalles del proyecto',field('Nombre','name',projectName())+field('Idea y objetivos','idea',p.idea||'',null,true,true)+field('Jefatura de proyecto','lead',p.lead??'',[['','Sin asignar'],...members().filter(([i])=>i&&i!==primary(p))],false,true)+'<small>Al elegir una jefatura, esta reportará directamente a Tommy. Los agentes nuevos dependerán de ella.</small><br>',d=>{
  if(catalog.some(c=>c.key!==id&&c.name.toLowerCase()===d.name.toLowerCase())){alert('Ese nombre ya existe.');return false}
  p.idea=d.idea;p.lead=d.lead?+d.lead:null
  if(p.lead)p.people[p.lead].boss=String(primary(p))
  catalog.find(c=>c.key===id).name=d.name;projects.selectedOptions[0].textContent=d.name
  write('list',catalog);save();view()
 })
 form.elements.idea.maxLength=3000
}
async function request(path,data,refresh=true){
 if(!linked)throw Error('Abre Sala con Abrir.command para conectar proveedores.')
 const headers={'X-Sala':boot,'Content-Type':'application/json'}
 const res=await fetch(path,{headers,...(data?{method:'POST',body:JSON.stringify(data)}:{}),signal:AbortSignal.timeout(path==='/folder'||data?.action==='publish'?125000:path==='/ask'?100000:18000)})
 if(res.status===403&&refresh){
  // El servidor cambia la credencial de arranque al reiniciar. Nunca repetir un POST ya aceptado.
  const session=await fetch('/session',{headers:{'X-Sala-Refresh':'1'},signal:AbortSignal.timeout(6000)})
  if(session.ok){
   const {token}=await session.json()
   if(/^[a-f0-9]{64}$/.test(token)){boot=token;return request(path,data,false)}
  }
 }
 const result=await res.json()
 if(!res.ok)throw Object.assign(Error(result.error||'Sesión de Sala interrumpida. Recarga la página.'),{status:res.status})
 return result
}
async function accounts(){
 sheet('Conexiones','<p>Usa tus sesiones de Terminal en este Mac. Sala no te pedirá contraseñas ni claves.</p><div id="accountList">Comprobando sesiones…</div><br><button type="button" class="roster" onclick="accounts()">Volver a comprobar</button>')
 const el=$('#accountList')
 try{
  const result=await request('/connections')
  el.innerHTML=providerOptions.map(([k,label])=>'<div class="item"><div class="grow"><b>'+label+'</b><small>'+esc(result[k].status)+'</small></div>'+(result[k].installed?'<button type="button" data-provider="'+k+'" class="roster">'+(result[k].status==='Sesión iniciada'?'Cambiar cuenta':'Conectar')+'</button>':'')+'</div>').join('')+'<small>Conectar abre el acceso oficial en Terminal. En Gemini elige iniciar sesión con Google y sal de la CLI al terminar. Solo una respuesta confirma el acceso al modelo.</small>'
  for(const btn of el.querySelectorAll('button'))btn.onclick=async()=>{
   try{await request('/login',{provider:btn.dataset.provider});btn.textContent='Ver Terminal'}catch(e){alert(e.message)}
  }
 }catch(e){el.textContent=e.message}
}

// Encargos y reuniones. La instantánea aprobada fija participantes, perfiles y límites.
function memory(i,q=p){
 for(const run of [...q.runs].reverse()){
  const report=[...run.events].reverse().find(e=>e.kind==='report'&&e.agent===i)
  if(report)return report.summary
 }
 return ''
}
function active(i){
 return p.runs.find(r=>!r.done&&r.agents.some(a=>a.id===i))
}
const submitting=new Set(),pending=new Set()
function stored(c){return c.key===id?p:hydrate(archiveRead(prefix+c.key),c.key)}
function addRoom(q,ids){
 const members=[...new Set(ids)].sort((a,b)=>a-b)
 const found=q.rooms.findIndex(r=>r.members.join()===members.join())
 if(found!==-1)return found
 return q.rooms.push({members,messages:[],draft:''})-1
}
function totals(i,q=p){
 const rows=q.people[i].messages.filter(m=>m.provider).concat(q.runs.flatMap(r=>r.events.filter(e=>e.agent===i&&e.kind==='usage')))
 if(i>0){
  const key=q.people[0].memberId.split(':')[0]
  for(const job of filmJobs)for(const call of job.calls)if(call.project===key&&call.agent===i)rows.push(call)
 }
 const sum=k=>rows.reduce((n,m)=>n+(m.usage?.[k]||0),0)
 return {input:sum('input'),output:sum('output'),total:sum('total'),unknown:rows.filter(m=>!m.usage).length}
}
function legacyConsumption(){
 let unknown=0,total=0
 const rows=p.people.map((a,i)=>{
  if(!i)return ''
  const t=totals(i);total+=t.total;unknown+=t.unknown
  return '<button type="button" class="item" onclick="chat('+i+')">'+avatar(a)+'<span class="grow">'+nameOf(i)+(a.retired?' · '+esc(a.status):'')+'<small>'+count(t.input)+' entrada · '+count(t.output)+' salida'+(t.unknown?' · '+t.unknown+' sin datos':'')+'</small></span>'+count(t.total)+'</button>'
 }).join('')
 sheet('Consumo de tokens','<p>'+esc(projectName())+' · <b>'+count(total)+' tokens</b></p>'+rows+'<small>Uso comunicado por las CLI en este proyecto, incluida la caché. El total puede incluir razonamiento. '+(unknown?unknown+' consultas sin datos de uso.':'')+' No incluye actividad externa ni importes.</small>')
}
function newTask(){
 const options=members().filter(([i])=>i&&p.people[i].status==='Activo')
 edit('Nueva tarea',field('Responsable','owner',current>0?current:primary(p),options)+field('Objetivo','goal','',null,true),d=>{
  chat(+d.owner);p.people[current].draft=d.goal;save();view();stageRun(d.goal);return false
 })
 form.elements.goal.maxLength=3000
 $('form .primary').textContent='Revisar encargo'
}
function createRoom(){
 const ids=members().filter(([i])=>i)
 sheet('Nueva conversación','<p>Elige de dos a doce agentes de este proyecto. Puedes participar en cualquier hilo.</p>'+ids.map(([i,title])=>'<label class="check"><input type="checkbox" value="'+i+'" '+(current===i?'checked':'')+'> '+esc(title)+'</label>').join('')+'<br><button class="primary" type="button" id="makeRoom">Abrir conversación</button>')
 $('#makeRoom').onclick=()=>{
  const selected=Array.from(form.querySelectorAll('input:checked'),el=>+el.value)
  if(selected.length<2||selected.length>12)return alert('Elige entre dos y doce agentes.')
  const k=addRoom(p,selected);save();openRoom(k)
 }
}
function openRoom(k){modal.close();if(chart.open)chart.close();roomIndex=k;current=-2;opened=true;view()}
const roomName=r=>r.members.map(i=>p.people[i].name).join(' · ')
const shortTime=at=>new Date(at||Date.now()).toLocaleTimeString('es-ES',{hour:'2-digit',minute:'2-digit'})
function messageHead(i,at,tag=''){
 return '<div class="msghead">'+avatar(p.people[i])+'<b>'+nameOf(i)+'</b>'+tag+'<time title="'+esc(new Date(at||Date.now()).toLocaleString('es-ES'))+'">'+shortTime(at)+'</time></div>'
}
function line(i,at,body,tag='',extra=''){
 return '<div class="line">'+messageHead(i,at,tag?'<span class="tag">'+esc(tag)+'</span>':'')+'<div class="msgtext">'+esc(body)+'</div>'+extra+'</div>'
}
function extraTimeline(push){
 decisionTimeline(push)
 filmTimeline(push)
 const room=p.rooms[roomIndex],team=current===-1
 if(room||team)(room?room.messages:p.posts).forEach(m=>push(m,line(0,m.at,m.body)))
 for(const c of globalChat()&&!p.projectOnly?catalog:[catalog.find(x=>x.key===id)]){
  const q=stored(c),local=c.key===id,who=local?current:primary(q)
  for(const r of q.runs){
   const inRoom=room&&r.room===roomIndex,root=r.roots.includes(who)
   const suffix=globalChat()?' · '+c.name:''
   if((root&&r.room==null)||inRoom)push(r,line(0,r.at,r.title,'Encargo'+suffix))
   if(r.error&&(root||inRoom))push(r,'<div class="notice">'+esc(r.error)+'</div>')
   for(const e of r.events){
    const from=e.agent,me=from===who,boss=e.to===who
    const pair=room&&room.members.length===2&&room.members.includes(from)&&room.members.includes(e.to)
    const source=local?from:current
    const info=r.agents.find(a=>a.id===from)
    const sender=local?'':q.people[from].name+' · '
    const tag=[r.workflow?.steps.find(s=>s.id===e.step)?.title,e.iteration?'Vuelta '+e.iteration:'',brands[info?.provider],info?.model].filter(Boolean).join(' · ')
    if(local&&p.studio&&r.workflow&&(me||boss||globalChat())){
     const label={candidate:'Autocontrol superado · pendiente del jefe',checking:'Revisión del responsable',approval:e.ok?'Entrega aprobada':'Corrección solicitada',rendering:'Blender',preview:'Revisión visual',reference:'Memoria audiovisual'}[e.kind]
     if(label)push(e,line(from,e.at,e.body,label+' · '+tag,e.kind==='preview'?'<button class="filmLink" onclick="previewPass('+q.runs.indexOf(r)+','+r.events.indexOf(e)+')">Ver render y código →</button>':''))
    }
    if(local&&p.studio&&(me||globalChat())&&r.workflow){
     if(e.kind==='start')push(e,line(from,e.at,'Empiezo el paso '+(r.workflow.steps.find(s=>s.id===e.step)?.title||e.step)+'.','En curso · '+tag))
     if(e.kind==='report'&&e.choice)push(e,line(from,e.at,e.choice,'Decisión · '+tag))
    }
    if(e.kind==='tool'&&me&&local)push(e,line(from,e.at,toolTitle(e),'Carpeta de trabajo',toolLog(e)))
    if(e.kind==='memorized'&&me&&local)push(e,'<div class="memoryReceipt">'+memoryLink(e,'Ver recuerdos guardados')+'</div>')
    if(e.kind==='announcement'&&team)push(e,line(from,e.at,e.body,'Anuncio'))
    if(local&&['dialogue','chat_error'].includes(e.kind)&&(pair||me||boss)){
     const k=q.rooms.findIndex(t=>t.members.length===2&&t.members.includes(from)&&t.members.includes(e.to))
     const link=pair||k<0?'':'<button class="inline" onclick="openRoom('+k+')">Ver conversación '+icon('arrow',14)+'</button>'
     push(e,line(from,e.at,e.body,(e.kind==='chat_error'?'Incidencia':e.reply?'Respuesta':'Consulta')+' a '+q.people[e.to].name+' · '+(r.workflow?.name||r.title).slice(0,60),link))
    }
    if(e.kind==='task'&&r.workflow&&local&&me)push(e,line(0,e.at,e.body,r.workflow.name))
    if(e.kind==='task'&&!r.workflow&&!r.roots.includes(from)&&(pair||me||boss)){
     if(local)push(e,line(e.to,e.at,e.body,'Para '+p.people[from].name))
    }
    if(e.kind==='correction'&&local&&(pair||me||boss))push(e,line(e.to,e.at,e.body,'Corrección '+e.round+' para '+p.people[from].name))
    if(e.kind==='review'&&local&&(me||e.decision==='aprobar'&&(e.targets.includes(who)||room?.members.length===2&&room.members.includes(from)&&e.targets.some(t=>room.members.includes(t))))){
     const label=e.decision==='aprobar'?'Aprobación':'Revisión '+e.round
     push(e,line(from,e.at,e.body,label+' · '+e.targets.map(t=>p.people[t].name).join(', ')))
    }
    if(['recovery','paused','resumed'].includes(e.kind)&&(me||root||inRoom))push(e,'<div class="notice">'+esc(e.body+suffix)+'</div>')
    if(e.kind==='advice'&&me)push(e,line(source,e.at,e.body,'Orientación · '+tag))
    if(e.kind==='loop'&&me)push(e,'<div class="notice">↻ Vuelta '+e.iteration+' · '+esc(e.body)+'</div>')
    if(e.kind==='incomplete'&&me)push(e,line(source,e.at,e.body,'Sin resumen'+suffix))
    if(e.kind==='plan'&&me)push(e,line(source,e.at,e.body,'Plan'+suffix))
    if(e.kind==='error'&&(me||boss||pair||inRoom))push(e,'<div class="notice">'+esc(sender+e.body+suffix)+'</div>')
    if(e.kind!=='report')continue
    if(me||inRoom){
     const u=r.events.slice(0,r.events.indexOf(e)).filter(x=>x.kind==='usage'&&x.agent===from).at(-1)?.usage
     push(e,line(source,e.at,e.body,(e.revised?'Entrega corregida · ':'')+tag+suffix,'<details class="inspect"><summary>Resumen para '+esc(q.people[e.to].name)+(u?' · '+count(u.total)+' tokens en el cierre':'')+'</summary><pre>'+esc(e.summary)+'</pre></details>'))
    }else if(boss||pair){
     const more=local?'<button class="inline" onclick="openRoom('+q.rooms.findIndex(t=>t.members.length===2&&t.members.includes(from)&&t.members.includes(e.to))+')">Ver conversación '+icon('arrow',14)+'</button>':'<button class="inline" onclick="target(catalog['+catalog.indexOf(c)+'].key)">Abrir proyecto</button>'
     if(local)push(e,line(from,e.at,e.summary,'Informe para '+q.people[e.to].name+suffix,room?'':more))
     else push(e,'<div class="notice"><b>'+esc(sender+c.name)+'</b><p>'+esc(e.summary)+'</p>'+more+'</div>')
    }
   }
   if(local&&r.done&&who>0&&r.events.length){
    const files=reviewLinks(r,q.runs.indexOf(r),root?null:who)
    if(files)push(r.events.at(-1),files)
   }
   if((r.stopped||r.failed&&!r.error)&&(root||inRoom))push({at:(r.events.at(-1)?.at||r.at)+1},'<div class="notice">'+stateOf(r)+esc(suffix)+'</div>')
  }
 }
}
function dotHandoff(){
 const rows=catalog.map(c=>{
  const q=stored(c)
  const reports=q.runs.flatMap(r=>r.events.filter(e=>e.kind==='report'&&(e.to===primary(q)||e.agent===primary(q))).map(e=>q.people[e.agent].name+' · '+e.summary))
  return reports.length?'## '+c.name+'\n'+reports.slice(-5).join('\n\n'):''
 }).filter(Boolean)
 sheet('Traspaso a tu Dot','<p>Tommy en Sala es un perfil local. Revisa los últimos informes de cada proyecto y pega lo que quieras compartir en tu Dot de ChatGPT.</p><textarea id="handover" rows="9"></textarea><div class="row"><button type="button" class="primary" id="copyReport">Copiar informe</button><a href="https://chatgpt.com/dots" target="_blank" rel="noopener noreferrer">Abrir Dots ↗</a></div>')
 $('#handover').value='Tommy, coordina estos proyectos y propón prioridades y bloqueos para dirección.\n\n'+(rows.join('\n\n')||'Aún no hay informes de jefatura.')
 $('#copyReport').onclick=async()=>{try{await navigator.clipboard.writeText($('#handover').value);$('#copyReport').textContent='Copiado'}catch{$('#handover').select()}}
}

function sidebar(){
 const personRow=i=>{
  const a=p.people[i],live=active(i),busy=running?.i===i||live
  return '<button class="contact filter '+(current===i?'selected':'')+'" onclick="chat('+i+')"><span class="portrait">'+avatar(a)+'<em class="'+(busy?'busy':a.status==='Activo'?'ready':'')+'"></em></span><span class="grow">'+nameOf(i)+'<small>'+esc(busy?(live?liveStatus(live,i):'Consulta en curso'):a.role)+'</small></span>'+(i===primary(p)?icon('globe',16):'')+'</button>'
 }
 const people=relations().map(x=>x.i).filter(i=>i&&i!==primary(p))
 return '<aside><div class="scroll"><label class="search">'+icon('search',16)+'<input type="search" id="filter" placeholder="Buscar chats" aria-label="Buscar chats" value="'+esc(searchTerm)+'"></label>'+
 '<div class="sectionLabel">Canales'+ib('plus','Nueva conversación','createRoom()')+'</div>'+
 '<button class="sideRow filter '+(current===-1?'selected':'')+'" onclick="chat(-1)">'+icon('hash')+'Equipo</button>'+
 p.rooms.map((r,k)=>'<button class="sideRow filter '+(roomIndex===k?'selected':'')+'" onclick="openRoom('+k+')">'+icon('chat')+'<span>'+esc(roomName(r))+'</span></button>').join('')+
 '<button class="sideRow" onclick="taskList()">'+icon('tasks')+'Tareas'+(p.runs.some(r=>!r.done)?'<span class="counter">'+p.runs.filter(r=>!r.done).length+'</span>':'')+'</button>'+
 (linked?'<button class="sideRow" id="openStudio" onclick="filmHome()">'+icon('layers')+'Encargos de Tommy'+(filmJobs.some(j=>['proposal','gate','error'].includes(j.stage))?'<span class="counter">!</span>':'')+'</button>':'')+
 '<button class="sideRow" id="openFlows" onclick="flowsPage()">'+icon('flow')+'Flujos de trabajo</button>'+
 (linked?'<button class="sideRow" id="openMemory" onclick="memoryPage()">'+icon('memory')+'Memoria del proyecto</button>':'')+
 (linked?'<button class="sideRow" id="openSpend" onclick="consumption()">'+icon('bars')+'<span>Consumo y presupuestos</span>'+spendBadge()+'</button>':'')+
 (linked?folderLink():'')+
 '<button class="sideRow" id="openCharacters" onclick="castList()">'+icon('face')+'Personajes</button>'+
 '<div class="sectionLabel">Agentes'+ib('org','Editar organigrama','structure()')+ib('plus','Añadir agente','person()')+'</div>'+personRow(primary(p))+people.map(personRow).join('')+'</div>'+
 '<div class="bottom"><button class="sideRow" onclick="skillsPage()">'+icon('book')+'Biblioteca de skills</button><button class="sideRow" onclick="accounts()">'+icon('connector')+'Conexiones</button><button class="contact self '+(current===0?'selected':'')+'" onclick="chat(0)">'+avatar(p.people[0])+'<span class="grow">'+nameOf(0)+'<small>Dirección · Tú</small></span>'+icon('right',16)+'</button></div></aside>'
}
function projectSidebar(){
 const agents=p.people.slice(1)
 const leaders=relations().filter(({i})=>i&&i!==primary(p)).slice(0,4)
 const total=agents.reduce((n,a,i)=>n+totals(i+1).total,0)
 const row=(i,indent)=>'<button onclick="chat('+i+')" class="treeRow '+(indent?(parentOf(i)===primary(p)?'indent':'indent nested'):'')+'">'+avatar(p.people[i])+'<span>'+nameOf(i)+'<small>'+esc(p.people[i].role)+'</small></span></button>'
 return '<div class="details"><div class="detailTop">Proyecto'+ib('pen','Editar proyecto','projectDetails()')+'</div><div class="detailScroll">'+landscape()+
 '<h3>'+esc(projectName())+'</h3><div class="idea">'+esc(p.idea||'Añade aquí la idea y los objetivos del proyecto.')+'</div>'+
 (linked?'<button class="workspaceButton" onclick="workspaceEditor()">'+folderIcon()+esc(p.workspace?.root?.split('/').pop()||'Asignar carpeta')+'</button>':'')+
 '<button class="textAction" onclick="markdownEditor()">'+icon('book',16)+'AGENTS.md'+icon('right',14)+'</button>'+
 '<div class="block"><div class="miniTitle"><button class="chartLink" onclick="structure()">Organigrama</button>'+ib('plus','Crear agente','person()')+'</div>'+row(primary(p),false)+leaders.map(({i,level})=>row(i,level>0&&parentOf(i)!==0)).join('')+
 '<button class="textAction" onclick="structure()">Editar organigrama ('+members().length+')'+icon('arrow',15)+'</button></div>'+
 '<button class="usage" onclick="consumption()">'+icon('bars')+'<span class="grow">Consumo de tokens<small>'+count(total)+' en el proyecto</small></span>'+icon('right',15)+'</button></div></div>'
}
function intro(){
 const global=globalChat()
 if(global&&p.demo&&p.lead===3&&[3,5,4].every(i=>present(i))&&!p.runs.length&&!p.jobs.length&&projectName()==='Plano · ejemplo'){
  const first='<div class="sample">Conversación de ejemplo</div>'
  return first+line(0,Date.now()-120000,'Tommy, ¿cómo está organizado el equipo de Plano?')+
   line(current,Date.now()-60000,'¡Hola, '+p.people[0].name+'! '+p.people[3].name+' dirige el proyecto y me reporta a mí.', 'Coordinación',
    '<div class="rosterCard"><div class="miniTitle">'+icon('team')+'Equipo de Plano</div>'+[3,5,4].map(i=>'<button onclick="chat('+i+')">'+avatar(p.people[i])+'<span class="grow"><b>'+nameOf(i)+'</b><small>'+esc(p.people[i].role)+'</small></span><span class="engine '+settings(i).engine+'">'+brands[settings(i).engine]+'</span>'+icon('right',15)+'</button>').join('')+'<button onclick="structure()" class="all">'+icon('org',16)+'Ver organigrama completo'+icon('arrow',16)+'</button></div>')+
   line(current,Date.now(),'Puedes darme un objetivo y dejar que lo reparta, o hablar directamente con cualquier agente.')
 }
 const room=p.rooms[roomIndex],team=current===-1
 const title=team?'Equipo de '+projectName():room?'Conversación de grupo':p.people[current].name
 const content=current>=0&&!present(current)?'Sin mensajes anteriores.':team?(p.idea||'Este es el canal de anuncios del proyecto.'):room?'Escribe para el grupo o inicia una ronda de respuestas entre los participantes.':global?'Coordino los proyectos y recibo los informes de sus responsables. Elige un proyecto y escríbeme un objetivo.':current===0?'Tus notas locales y los informes que recibes de Tommy.':'Envía una consulta o encarga una tarea para recibir un resultado y un resumen.'
 return '<div class="intro">'+(current>=0?avatar(p.people[current]):icon('team',36))+'<h2>'+esc(title)+'</h2><p>'+esc(content)+'</p>'+(team||global?'<button class="roster" onclick="structure()">Abrir organigrama</button>':'')+'</div>'
}
function coordinationScope(){
 return '<label class="coordinationScope"><input type="checkbox" '+(p.projectOnly?'checked':'')+' onchange="p.projectOnly=this.checked;save();view()"> Solo este proyecto</label>'
}
function topbar(a,team,room){
 const i=current, global=globalChat(), cfg=i>0?settings(i):null, live=i>0&&active(i)
 const title=room?roomName(room):a.name
 const text=team?members().length+' participantes · '+projectName():room?room.members.length+' agentes · '+projectName():global?'Coordinación global':i===0?'Dirección · Tú':a.role
 const status=running?.i===i?'Consulta en curso':live?liveStatus(live,i):coordinationStatus(i)||(i>0&&a.status!=='Activo'?a.status:'Sin ejecución activa')
 const details=team?'<div class="tools"><button class="roster" onclick="structure()">Ver equipo</button><button class="roster" onclick="markdownEditor()">Editar AGENTS.md</button></div>':
 room||!present(i)?'':global?'<div class="tools">'+ib('tasks','Asignar encargo','job()').replace('</button>','<span class="sr">Asignar encargo</span></button>')+ib('pen','Editar perfil global','person(current)').replace('</button>','<span class="sr">Editar perfil global</span></button>')+'</div>':'<button class="editPerson" onclick="person(current)">'+icon('pen',16)+'<span>Editar perfil</span></button>'
 return '<div class="chatTop"><button class="back" onclick="opened=false;view()">←</button>'+(i>=0&&present(i)?'<button class="castShortcut" aria-label="Cambiar imagen de '+esc(title)+'" title="Editar personaje" onclick="editCharacter(current)">'+avatar(a)+icon('pen',12)+'</button>':avatar(a))+'<div class="identity grow"><strong>'+esc(title)+'</strong><div>'+esc(text)+(cfg?.model?' · '+esc(cfg.model):'')+'</div><small class="sr">'+(i>0?'Rol · '+esc(a.role)+' · ':'')+'Proyecto · '+esc(projectName())+' · '+esc(status)+'</small></div>'+details+
 '<button class="icon kebab" aria-label="Acciones" onclick="menu()">•••</button>'+ib('side','Panel del proyecto','togglePanel()','panelButton')+'</div>'+
 '<div class="contextBar">'+agentInfoButton(i)+(global?selector()+coordinationScope():'')+(i>0?'<span class="state '+(live||running?.i===i?'live':'')+'"><em></em>'+esc(status)+'</span><button class="token" onclick="consumption(\'agent\',current)">'+icon('layers',15)+count(totals(i).total)+' tokens</button>':'')+(linked&&i>0&&present(i)?'<button onclick="memoryPage(current)">Memoria</button><button onclick="workspaceEditor(current)">Permisos</button>':'')+(i>0&&revision(i)?'<span>Directriz v'+revision(i)+'</span>':'')+(global?'<button class="dotLink" onclick="dotHandoff()">Traspaso a Dot ↗</button>':i>0&&parentOf(i)!==null?'<button onclick="chat('+parentOf(i)+')">Reporta a '+nameOf(parentOf(i))+'</button>':team?'<button onclick="projectDetails()">Idea del proyecto</button>':room?'<button onclick="structure()">Participantes</button>':'')+'</div>'
}
function composer(team,room){
 if((current>=0&&!present(current))||room?.members.some(i=>!present(i))){
  const reason=room?'Hay participantes que ya no están en el equipo.':'Perfil '+p.people[current].status.toLowerCase()+'.'
  return '<footer class="historyOnly">'+esc(reason)+' Historial de solo lectura. <button class="roster" onclick="structure()">Ver organigrama</button></footer>'
 }
 const single=current>0
 const to=team?'Equipo':room?'la conversación':single?p.people[current].name:'tus notas'
 return '<footer><div class="composer"><textarea id="draft" rows="2" placeholder="Escribe a '+esc(to)+'…" aria-label="Mensaje"></textarea><div class="row">'+
 (team?'<button aria-label="Mencionar" onclick="publicMessage()">@</button>':ib('plus','Nueva tarea','newTask()'))+
 (linked&&globalChat()&&!room?'<button id="filmCreate" aria-label="Crear un encargo autónomo con Tommy" title="Crear un encargo autónomo con Tommy" onclick="filmNew()">'+icon('layers',16)+'<span>Nuevo proyecto</span></button>':'')+
 (single&&linked?'<button class="provider" onclick="consult()" title="Consulta directa"><span class="engine '+settings(current).engine+'">'+brands[settings(current).engine]+' ↗</span></button>':'')+
 '<span class="grow"></span><button id="send" title="'+(team?'Publicar':'Guardar mensaje local')+'">'+(team?'Publicar':linked?icon('save',16)+'Local':'Enviar ↑')+'</button>'+
 (linked&&(single||room)?'<button class="primary" id="runTask" onclick="stageRun($(\'#draft\').value)">'+(room?'Consultar grupo':globalChat()?'Equipo actual':'Encargar')+icon('send',17)+'</button>':'')+
 '</div></div><div class="hint">'+(single&&linked?'Consulta con '+brands[settings(current).engine]+' o encarga una tarea con informe.':team?'Los anuncios son visibles para todo el equipo.':'')+'</div></footer>'
}
function filterChats(){
 for(const el of document.querySelectorAll('aside .filter'))el.hidden=!el.textContent.toLowerCase().includes(searchTerm.toLowerCase())
}
function togglePanel(){
 if(matchMedia('(max-width: 1080px)').matches)projectDetails()
 else{sideHidden=!sideHidden;$('section').classList.toggle('noSide',sideHidden)}
}
function redraw(){
 const focus=document.activeElement?.id, start=document.activeElement?.selectionStart,end=document.activeElement?.selectionEnd
 const log=$('#log'),scroll=log.scrollHeight-log.scrollTop-log.clientHeight>70?log.scrollTop:null
 view()
 if(scroll!==null)$('#log').scrollTop=scroll
 if(['draft','filter'].includes(focus)&&$('#'+focus)){const el=$('#'+focus);el.focus();el.setSelectionRange(start,end)}
}
function view(){
 const team=current===-1,room=p.rooms[roomIndex]
 const a=team?{name:'Equipo'}:room||p.people[current]
 const jobs=p.jobs.map((j,k)=>({...j,k})).filter(j=>team||+j.owner===current).sort((x,y)=>(x.state==='Hecho')-(y.state==='Hecho')||(y.state==='En curso')-(x.state==='En curso')||y.k-x.k)
 const work=jobs.map(j=>'<div class="row"><button class="task"  onclick="job('+j.k+')"><b>'+phase(j.state)+'</b> · '+esc(projectName())+' · '+task(j.k)+(team?' · '+nameOf(j.owner):'')+'<small>'+esc(j.progress||j.change||'Sin avance registrado')+(j.block?' · Bloqueo: '+esc(j.block):'')+'</small></button>'+(linked&&current>0&&j.state!=='Hecho'?'<button class="roster" onclick="stageRun(p.jobs['+j.k+'].title)">Ejecutar</button>':'')+'</div>')
 p.runs.forEach((r,k)=>{
  const dialogue=!r.done&&room?.members.length===2&&r.events.some(e=>e.kind==='dialogue'&&room.members.includes(e.agent)&&room.members.includes(e.to))
  if(!r.done&&(team||dialogue||r.room!=null&&r.room===roomIndex||r.agents.some(x=>x.id===current))){
   work.unshift(pinnedRun(r,k))
  }
 })
 const history=timeline(team,a),top=$('aside .scroll')?.scrollTop||0
 $('#projectIcon').innerHTML=icon(p.demo?'camera':'layers',19)
 $('main').innerHTML='<section class="'+(opened?'open ':'')+(sideHidden?'noSide':'')+'">'+sidebar()+'<article>'+topbar(a,team,room)+
 (work.length?'<div class="pinned">'+work[0]+(work.length>1?'<details><summary>Otros encargos ('+(work.length-1)+')</summary>'+work.slice(1).join('')+'</details>':'')+'</div>':'')+
 '<div id="log" role="log">'+(history||intro())+'</div>'+composer(team,room)+'</article>'+projectSidebar()+'</section>'
 $('aside .scroll').scrollTop=top
 $('#filter').oninput=e=>{searchTerm=e.target.value;filterChats()};filterChats()
 const draft=$('#draft')
 if(!draft){$('#log').scrollTop=$('#log').scrollHeight;return}
 draft.value=team?p.teamDraft||'':a.draft||''
 draft.oninput=()=>{if(team)p.teamDraft=draft.value;else a.draft=draft.value;save()}
 $('#send').onclick=()=>{
  const body=draft.value.trim()
  if(!body)return
  if(!team&&!room)return logMessage(body)
  if(team&&p.jobs.length)return publicMessage()
  ;(room?room.messages:p.posts).push({body,at:Date.now()})
  if(room)room.draft='';else p.teamDraft=''
  save();view();$('#draft').focus()
 }
 draft.onkeydown=e=>{
  if(e.key==='Enter'&&!e.shiftKey&&!e.isComposing){
   e.preventDefault()
   if((e.metaKey||e.ctrlKey)&&$('#runTask'))$('#runTask').click()
   else if(current>0&&linked)consult()
   else $('#send').click()
  }
 }
 if(history)$('#log').scrollTop=$('#log').scrollHeight
}
