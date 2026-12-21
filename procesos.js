// Las conversaciones pertenecen al encargo. Los invitados solo pueden contestar mensajes.
function chatOptions(actors){
 const options=members().filter(([i])=>i>0&&p.people[i].status==='Activo')
 if(options.length<2)return ''
 return '<div class="chatOptions">'+field('Conversaciones autónomas','chatLimit',actors?.size>1?2:0,
  [[0,'Desactivadas'],[1,'1 intercambio'],[2,'2 intercambios'],[4,'4 intercambios'],[6,'6 intercambios']])+
  '<div id="chatScope" hidden><small>Cualquier participante puede responder, aunque su paso se omita. Cada pregunta y respuesta añade hasta dos consultas al encargo.</small>'+
  '<details id="guestBox"><summary>Invitar a otros agentes a responder</summary><small>Solo reciben su perfil, la idea del proyecto y el diálogo de esa tarea. Sin herramientas.</small>'+
  options.map(([i,label])=>'<label class="check"><input type="checkbox" name="guest" value="'+i+'"> '+esc(label)+'</label>').join('')+'</details></div></div>'
}
function configureChats(payload,ids){
 if(!form.elements.chatLimit)return
 const n=+form.elements.chatLimit.value
 payload.chatLimit=n
 $('#chatScope').hidden=!n
 const boxes=Array.from(form.querySelectorAll('[name=guest]'))
 for(const box of boxes)box.parentElement.hidden=ids.has(+box.value)
 $('#guestBox').hidden=boxes.every(box=>box.parentElement.hidden)
 payload.guests=boxes.filter(b=>n&&b.checked&&!ids.has(+b.value)).map(b=>+b.value)
 if(n&&ids.size+payload.guests.length<2){
  $('#guestBox').open=true
  throw Error('Invita a otro agente para conversar o desactiva los intercambios.')
 }
}
const flowRules={success:'Si termina bien',failure:'Si falla',always:'Al terminar',yes:'Si decide sí',no:'Si decide no'}
const flowLabels={success:'Éxito',failure:'Fallo',always:'Fin',yes:'Sí',no:'No'}
const loopQuestion='¿La entrega cumple todos los requisitos del objetivo?'
const loopGoals={yes:'La decisión sea sí',no:'La decisión sea no',success:'El tramo termine sin errores',tests:'Pasen todas las pruebas',human:'Yo apruebe la entrega',count:'Completar todas las vueltas'}
const loopContext={summary:'Resumen y errores pendientes',errors:'Solo errores y decisiones',none:'Sin relevo entre vueltas'}
const loopActions={ask:'Pedirme indicaciones',escalate:'Consultar al jefe, a Tommy y luego a mí',fail:'Cerrar con incidencia'}
const newLoop=(to,until='yes')=>({to,until,max:5,minutes:30,tokens:0,usd:0,stall:3,context:'summary',onStall:'ask'})
const loopEnds=flow=>flow.steps.filter(s=>s.loop)
function loopPlan(flow){
 const map=new Map(flow.steps.map(s=>[s.id,s]))
 const parents=new Map()
 function ancestors(s){
  if(!parents.has(s.id)){
   const list=new Set([s.id])
   parents.set(s.id,list)
   for(const d of s.deps)for(const id of ancestors(map.get(d.from)))list.add(id)
  }
  return parents.get(s.id)
 }
 let maximum=map.size
 const owner=new Map(),groups=new Map()
 for(const end of loopEnds(flow)){
  const cfg=end.loop
  if(!ancestors(end).has(cfg.to))throw Error('El inicio del loop de «'+end.title+'» ya no está conectado. Elige otro paso de retorno.')
  for(const key of ancestors(end)){
   if(!ancestors(map.get(key)).has(cfg.to))continue
   if(owner.has(key))throw Error('Dos loops incluyen «'+map.get(key).title+'». Separa los tramos para que cada paso pertenezca a un solo loop.')
   owner.set(key,end.id)
   maximum+=cfg.max-1
  }
  maximum+=cfg.advisors?.length||0
 }
 const group=key=>owner.get(key)||key
 for(const s of flow.steps){
  const key=group(s.id)
  if(!groups.has(key))groups.set(key,new Set())
  for(const d of s.deps)if(group(d.from)!==key)groups.get(key).add(group(d.from))
 }
 while(groups.size){
  const ready=[...groups].filter(([,parents])=>![...parents].some(id=>groups.has(id)))
  if(!ready.length)throw Error('Dos loops esperan la salida del otro. Elimina una dependencia cruzada.')
  for(const [key] of ready)groups.delete(key)
 }
 return {maximum,owner}
}
function loopPreview(flow){
 return loopEnds(flow).map(s=>{
  const l=s.loop,start=flow.steps.find(t=>t.id===l.to)
  const limits=[l.max+' vueltas',l.minutes?l.minutes+' min':'',l.tokens?count(l.tokens)+' tokens':'',l.usd?l.usd+' USD':''].filter(Boolean)
  const advisors=l.advisors?.map(nameOf).join(' → ')
  return '<div class="loopBox"><b>↻ '+esc(start.title)+(s===start?'':' → '+esc(s.title))+'</b><small>'+loopGoals[l.until]+' · '+limits.join(' · ')+'</small><small>'+loopContext[l.context]+(l.stall&&!['count','human'].includes(l.until)?' · Tras '+l.stall+' resultados iguales, '+loopActions[l.onStall].toLowerCase():'')+'</small>'+
   (advisors?'<small>Orientación con el último resumen o error · '+advisors+' → Dirección</small>':'')+
   (l.until==='tests'?'<small>Se ejecutarán las pruebas autorizadas en la copia de '+nameOf(s.agent)+' al final de cada vuelta. Cuentan como operaciones.</small>':'')+'</div>'
 }).join('')
}
function loopProgress(r){
 return loopEnds(r.workflow).map(s=>{
  const l=s.loop,st=r.loops?.[s.id]
  if(!st)return ''
  const title={waiting:'Necesita tu decisión',advice:'Escalando',advising:'Consultando',pending:'En espera',running:'En curso',success:'Completado',failure:'Incidencia',skipped:'Omitido',stopped:'Detenido'}[st.status]
  const e=r.events[st.previous],waiting=st.status==='waiting'&&!r.done
  const cost=(st.amount/1e9).toLocaleString('es',{maximumFractionDigits:6})
  const costLabel=st.unpriced&&!st.amount?'Coste sin valorar':(st.unpriced?'Coste parcial · ':'')+cost+' USD'
  const history=r.events.filter(e=>e.loop===s.id&&['report','error','advice','loop'].includes(e.kind))
  return '<div class="loopBox '+st.status+'"><b>↻ '+esc(s.title)+' · Vuelta '+st.iteration+' de '+l.max+'</b><small>'+title+' · '+count(st.tokens)+(st.unknown?'*':'')+' tokens · '+costLabel+'</small>'+
   '<progress max="'+l.max+'" value="'+(st.status==='pending'?0:st.iteration)+'"></progress>'+
   (st.reason?'<small>'+esc(st.reason)+'</small>':'')+
   (waiting?'<p>'+esc(e?.summary||e?.body||'')+'</p>'+(e?.summary?'<details data-step="delivery-'+st.ticket+'"><summary>Revisar entrega completa</summary><p>'+esc(e.body)+'</p></details>':'')+'<textarea maxlength="1000" rows="2" aria-label="Indicación para el equipo" placeholder="Indicación para el equipo (opcional)"></textarea><div class="loopControls" data-ticket="'+st.ticket+'">'+
    (st.iteration<l.max?'<button type="button" class="inline" data-answer="repeat">Pedir cambios</button>':'')+
    (l.until==='human'&&st.valid?'<button type="button" class="primary" data-answer="accept">Aprobar</button>':'')+
    '<button type="button" data-answer="reject">Rechazar</button></div>':'')+
   (history.length?'<details data-step="loop-'+st.ticket+'-'+s.id+'"><summary>Historial de vueltas</summary>'+
    history.map(e=>'<p><b>'+e.iteration+' · '+esc(r.workflow.steps.find(t=>t.id===e.step)?.title||'')+'</b> '+esc(e.summary||e.body)+'</p>').join('')+'</details>':'')+'</div>'
 }).join('')
}
document.addEventListener('click',async e=>{
 const b=e.target.closest('.loopControls button')
 if(!b)return
 const ticket=+b.parentElement.dataset.ticket,r=p.runs[+$('#runDetail').dataset.index]
 const step=Object.keys(r.loops).find(id=>r.loops[id].status==='waiting'&&r.loops[id].ticket===ticket)
 const decision=b.dataset.answer
 const note=decision==='accept'?'':b.closest('.loopBox').querySelector('textarea').value
 if(decision==='reject'&&!confirm('¿Cerrar este loop con una incidencia?'))return
 if(note===null||!step)return
 if(note.length>1000)return alert('Escribe hasta 1000 caracteres.')
 b.disabled=true
 try{await request('/loop',{key:r.key,step,ticket,decision,note});poll()}
 catch(err){alert(err.message);b.disabled=false}
})

function flowPreview(flow,goal){
 return '<b>'+esc(flow.name)+'</b>'+field('Objetivo de esta ejecución','flowGoal',goal,null,true)+loopPreview(flow)+
  '<details class="inspect"><summary>'+flow.steps.length+' pasos · Ver instrucciones y condiciones</summary>'+
  flow.steps.map(s=>'<p><b>'+esc(s.title)+' · '+nameOf(s.agent)+'</b><small>'+esc(s.task)+(s.question?' · '+esc(s.question):'')+'</small>'+
   s.deps.map(d=>esc(flow.steps.find(t=>t.id===d.from).title)+' · '+flowRules[d.when]).join(s.join==='all'?' y ':' o ')+'</p>').join('')+'</details>'
}
function flowSnapshot(flow){
 return {name:flow.name,steps:flow.steps.map(({id,title,agent,loop})=>({id,title,agent,loop}))}
}
function flowProgress(r,names){
 const chats=r.chatLimit?'<small>Intercambios autónomos · '+(r.chats||0)+' / '+r.chatLimit+'</small>':''
 if(!r.workflow)return chats
 const labels={pending:'En espera',queued:'En cola',running:'En curso',success:'Hecho',failure:'Incidencia',skipped:'Omitido',stopped:'Detenido'}
 return chats+'<h3>'+esc(r.workflow.name)+'</h3>'+loopProgress(r)+'<div class="flowProgress">'+r.workflow.steps.map((s,k)=>{
  const state=r.steps?.[s.id]||{status:r.done?'stopped':'pending'}
  const result=r.events[state.result]
  const detail=result?.summary||result?.body||(state.status==='skipped'?'No se cumplieron las condiciones.':'')
  return '<div class="'+state.status+'"><b>'+(k+1)+'</b><div class="grow">'+esc(s.title)+'<small>'+names(s.agent)+'</small></div><span>'+labels[state.status]+(state.decision?' · '+flowLabels[state.decision]:'')+'</span>'+
   (detail?'<details data-step="'+k+'"><summary>'+(result?.summary?'Ver entrega':'Ver motivo')+'</summary><p>'+esc(result?.body||detail)+'</p>'+
    (result?.summary?'<small>Resumen compartido</small><p>'+esc(detail)+'</p>':'')+'</details>':'')+'</div>'
 }).join('')+'</div>'
}
function flowLog(e,names){
 const room=p.rooms.findIndex(row=>row.members.length===2&&row.members.includes(e.agent)&&row.members.includes(e.to))
 const link=room<0?'':' <button type="button" class="inline" onclick="openRoom('+room+')">Ver conversación</button>'
 return '<div class="stepLog"><small>'+shortTime(e.at)+' · '+names(e.agent)+(e.to?' → '+names(e.to):'')+'</small><b>'+
  ({skipped:'Omitido',dialogue:e.reply?'Respuesta':'Consulta',chat_error:'Incidencia'})[e.kind]+'</b> · '+esc(e.body)+link+'</div>'
}

// Los flujos de un proyecto usan índices estables del equipo. Las plantillas solo guardan roles.
const flowEditor=document.createElement('dialog')
flowEditor.id='flowEditor'
flowEditor.setAttribute('aria-label','Editor de flujos')
document.body.append(flowEditor)
const flowLibrary=()=>JSON.parse(archiveRead(prefix+'flowTemplates')||'[]')
const flowClone=value=>JSON.parse(JSON.stringify(value))
const flowPeople=()=>members().filter(([i])=>i>0&&p.people[i].status==='Activo')
const flowRole=i=>settings(i).role||p.people[i].role
const flowActive=i=>i>0&&present(i)&&p.people[i].status==='Activo'
const flowCount=f=>f.steps.length+(f.steps.length===1?' paso':' pasos')+(loopEnds(f).length?' · ↻ '+loopEnds(f).length:'')
const flowReady=f=>f.steps.every(s=>flowActive(s.agent))
function launchFlow(f){
 if(!flowReady(f))return alert('Edita el flujo y reasigna los pasos sin agente activo.')
 const steps=f.steps.map(({id,agent,title,task,question,join,deps,loop,recall})=>({id,agent,title,task,question,join,deps,loop:loop&&{...loop},recall}))
 for(const end of loopEnds({steps})){
  const cfg=end.loop,author=steps.find(s=>s.id===cfg.to)?.agent
  cfg.advisors=cfg.onStall==='escalate'&&cfg.stall&&!['count','human'].includes(cfg.until)?[...new Set([parentOf(author),primary(p)])].filter(i=>i!==author&&flowActive(i)):[]
 }
 try{loopPlan({steps})}catch(e){return alert(e.message)}
 stageRun('Ejecuta el flujo «'+f.name+'».',steps[0].agent,{name:f.name,steps})
}
function flowsPage(){
 const templates=flowLibrary()
 const row=(f,k,template)=>{
  const roles=new Set(f.steps.map(s=>template?s.role:flowActive(s.agent)?p.people[s.agent].name:'Sin asignar'))
  return '<div class="flowItem"><span>'+icon(template?'layers':'flow',20)+'</span><button type="button" class="grow" data-edit="'+k+'"><b>'+esc(f.name)+'</b><small>'+flowCount(f)+' · '+esc([...roles].join(', '))+'</small></button>'+
   (template?'<button type="button" data-use="'+k+'" class="inline">Usar</button>':'<button type="button" data-run="'+k+'" class="inline" '+(!flowReady(f)?'disabled':'')+'>Ejecutar</button>')+
   '<button type="button" data-delete="'+k+'" class="icon" aria-label="Eliminar '+esc(f.name)+'" title="Eliminar">'+icon('close',16)+'</button></div>'
 }
 sheet('Flujos de trabajo','<div id="flowsHome"><div class="flowIntro"><span class="grow">'+esc(projectName())+'<small>Conecta tareas, reparte el trabajo y decide qué ocurre después.</small></span><button type="button" class="primary" id="newFlow">'+icon('plus',16)+'Nuevo flujo</button></div>'+
  '<h3>Mis flujos</h3><div id="myFlows">'+(p.flows.map((f,k)=>row(f,k,false)).join('')||'<p class="flowBlank">Crea un flujo desde cero o adapta una plantilla.</p>')+'</div>'+
  '<h3>Plantillas <small>Disponibles en todos tus proyectos</small></h3>'+
  '<div id="flowTemplates">'+templates.map((f,k)=>row(f,k,true)).join('')+'</div>'+
  '<div class="flowExamples"><button type="button" data-example="loop"><strong>↻</strong>Revisión en loop<small>Corregir hasta aprobar</small></button><button type="button" data-example="parallel">'+icon('org',21)+'En paralelo<small>Dos análisis y una síntesis</small></button><button type="button" data-example="decision">'+icon('flow',21)+'Revisión con decisión<small>Aprobar o pedir cambios</small></button></div></div>')
 $('#newFlow').onclick=()=>editFlow()
 for(const b of form.querySelectorAll('[data-example]'))b.onclick=()=>editFlow(exampleFlow(b.dataset.example))
 for(const b of form.querySelectorAll('[data-run]'))b.onclick=()=>launchFlow(p.flows[b.dataset.run])
 for(const b of form.querySelectorAll('[data-edit],[data-use]'))b.onclick=()=>{
  const k=+(b.dataset.edit??b.dataset.use)
  if(b.closest('#flowTemplates')){
   const f=flowClone(templates[k])
   for(const s of f.steps){
    const matches=flowPeople().filter(([i])=>flowRole(i).trim().toLowerCase()===s.role.trim().toLowerCase())
    s.agent=matches.length===1?matches[0][0]:null
   }
   editFlow(f)
  }else editFlow(p.flows[k],k)
 }
 for(const b of form.querySelectorAll('[data-delete]'))b.onclick=()=>{
  const k=+b.dataset.delete,template=b.closest('#flowTemplates'),list=template?templates:p.flows
  if(!confirm('¿Eliminar '+(template?'la plantilla de todos los proyectos':'el flujo del proyecto')+' «'+list[k].name+'»? Las ejecuciones se conservan.'))return
  list.splice(k,1)
  if(template)write('flowTemplates',list)
  else save()
  flowsPage()
 }
}
function newFlowStep(n,agent){
 return {id:uid(),title:'Paso '+n,agent,task:'',question:'',join:'all',deps:[],x:48,y:58}
}
function exampleFlow(kind){
 const team=flowPeople().map(([i])=>i).sort((a,b)=>Number(a===primary(p))-Number(b===primary(p)))
 const steps=[]
 function add(title,task,actor,parents=[],when='success',question=''){
  const s=newFlowStep(steps.length+1,team[actor%team.length]??null)
  steps.push({...s,title,task,question,deps:parents.map(k=>({from:steps[k].id,when}))})
 }
 if(kind==='parallel'){
  add('Propuesta','Describe una solución viable y los recursos que requiere.',1)
  add('Riesgos','Identifica las limitaciones y cómo comprobarlas.',2)
  add('Síntesis','Integra ambas perspectivas en una recomendación con próximos pasos.',0,[0,1])
  return {name:'Análisis en paralelo',steps}
 }
 add('Preparar propuesta','Crea una propuesta para el objetivo y resume sus puntos clave.',1)
 add('Revisar','Verifica que la propuesta cumpla el objetivo. Justifica tu decisión e indica las carencias.',0,[0],'success','¿Cumple los requisitos del objetivo?')
 add('Entregar','Resume la solución aprobada y los próximos pasos.',0,[1],'yes')
 if(kind==='loop'){
  steps[1].loop=newLoop(steps[0].id)
  steps[2].deps[0].when='success'
  steps[1].question=loopQuestion
  steps[0].task='Prepara la propuesta. En cada vuelta corrige los puntos de la revisión anterior e incluye los cambios en el resumen.'
  return {name:'Revisión en loop',steps}
 }
 add('Corregir','Resuelve las carencias señaladas y entrega una propuesta corregida.',1,[1],'no')
 return {name:'Revisión con decisión',steps}
}

// El borrador se mantiene separado del proyecto y de las ejecuciones en curso.
function editFlow(source,index){
 const box=flowEditor,project=id
 const f=source?flowClone(source):{name:'Nuevo flujo',steps:[newFlowStep(1,p.lead||primary(p))]}
 const steps=f.steps, W=212,H=106, DX=310,DY=170
 const find=key=>steps.find(s=>s.id===key)
 const rank=s=>steps.indexOf(s)+1
 const outgoing=s=>steps.filter(t=>t.deps.some(d=>d.from===s.id))
 const requiresDecision=s=>['yes','no'].includes(s.loop?.until)||steps.some(t=>t.deps.some(d=>d.from===s.id&&['yes','no'].includes(d.when)))
 let selected=steps[0],wire=null,scale=1,dirty=false,drag=null,feedback,loopTab=false
 modal.close()
 box.innerHTML='<div class="flowHead"><button class="icon" id="flowBack" title="Volver a flujos" aria-label="Volver a flujos">'+icon('right')+'</button>'+
  '<div class="grow"><small>'+icon('flow',14)+esc(projectName())+'</small><input maxlength="90" value="'+esc(f.name)+'" aria-label="Nombre del flujo" id="flowName"></div>'+
  '<div class="flowActions"><button id="templateFlow">'+icon('layers',16)+'<span>Guardar como </span>plantilla</button><button id="saveFlow">Guardar</button><button id="runFlow" class="primary">'+icon('send',15)+'Ejecutar</button></div></div>'+
  '<div class="flowMain"><div class="flowCanvas"><div class="flowTools"><button id="addStep">'+icon('plus',16)+'Añadir paso</button><button id="addLoop">↻ Loop</button><button id="arrangeFlow">'+icon('org',15)+'Ordenar</button><small id="flowCount"></small></div>'+
  '<div id="flowScroll"><div id="flowSize"><div id="flowBoard"><svg id="flowEdges" aria-hidden="true"></svg><div id="flowCards"></div></div></div></div>'+
  '<div class="flowFoot"><div id="flowHint" role="status"></div><div><button id="zoomOut" aria-label="Alejar">−</button><button id="fitFlow" title="Ajustar al lienzo"></button><button id="zoomIn" aria-label="Acercar">+</button></div></div></div>'+
  '<div id="flowInspector"></div></div>'
 box.showModal()
 const board=$('#flowBoard'),viewport=$('#flowScroll'),size=$('#flowSize'),cards=$('#flowCards')
 const edges=$('#flowEdges'),info=$('#flowInspector'),hint=$('#flowHint')
 const card=s=>cards.children[rank(s)-1]
 function note(text='',error=false){
  clearTimeout(feedback)
  hint.classList.toggle('flowError',error)
  hint.textContent=text||(wire?'Elige el paso de destino o pulsa Esc.':'Arrastra las tarjetas. Usa el punto de salida para conectar dos pasos.')
  if(text&&!error)feedback=setTimeout(()=>note(),5500)
 }
 function change(){dirty=true;$('#saveFlow').textContent='Guardar';note()}
 function arrange(){
  const levels=new Map()
  function depth(s){
   if(!levels.has(s))levels.set(s,s.deps.length?1+Math.max(...s.deps.map(d=>depth(find(d.from)))):0)
   return levels.get(s)
  }
  const cols=[]
  for(const s of steps)(cols[depth(s)]??=[]).push(s)
  const rows=Math.max(...cols.map(col=>col.length))
  cols.forEach((col,x)=>col.forEach((s,y)=>{
   s.x=48+x*DX;s.y=46+(y+(rows-col.length)/2)*DY
  }))
 }
 function layout(fit=false){
  if(fit){
   const left=Math.min(...steps.map(s=>s.x)),top=Math.min(...steps.map(s=>s.y))
   const width=Math.max(...steps.map(s=>s.x))-left+W,height=Math.max(...steps.map(s=>s.y))-top+H+(loopEnds(f).length?66:0)
   scale=Math.max(.35,Math.min(1,viewport.clientWidth/(width+96),viewport.clientHeight/(height+92)))
   const dx=Math.round(Math.max(48,(viewport.clientWidth/scale-width)/2)-left)
   const dy=Math.round(Math.max(46,(viewport.clientHeight/scale-height)/2)-top)
   for(const s of steps){
    s.x+=dx;s.y+=dy
    card(s).style.left=s.x+'px';card(s).style.top=s.y+'px'
   }
   paintEdges()
   viewport.scrollTo(0,0)
  }
  const w=Math.max(viewport.clientWidth/scale,Math.max(...steps.map(s=>s.x))+W+48)
  const h=Math.max(viewport.clientHeight/scale,Math.max(...steps.map(s=>s.y))+H+46+(loopEnds(f).length?66:0))
  size.style.width=Math.ceil(w*scale)+'px';size.style.height=Math.ceil(h*scale)+'px'
  board.style.width=w+'px';board.style.height=h+'px';board.style.transform='scale('+scale+')'
  $('#fitFlow').textContent=Math.round(scale*100)+'%'
 }
 function center(s){
  const a=card(s).getBoundingClientRect(),b=viewport.getBoundingClientRect()
  if(a.left<b.left||a.right>b.right||a.top<b.top||a.bottom>b.bottom){
   viewport.scrollBy(a.left+a.width/2-b.left-b.width/2,a.top+a.height/2-b.top-b.height/2)
  }
 }
 function paintEdges(point){
  let lines='',labels=''
  const colors={success:'#8473c6',failure:'#cb5c63',always:'#76869b',yes:'#14836b',no:'#be7023'}
  for(const s of steps)for(const d of s.deps){
   const a=find(d.from),x=a.x+W,y=a.y+H/2,u=s.x,v=s.y+H/2
   const color=colors[d.when],bend=Math.max(54,(u-x)*.54)
   let path='M'+x+' '+y+' C'+(x+bend)+' '+y+' '+(u-bend)+' '+v+' '+u+' '+v
   let lx=(x+u)/2,ly=(y+v)/2
   if(u-x<36){
    if(Math.abs(y-v)<H+50)ly=Math.max(y,v)+H/2+30
    path='M'+x+' '+y+' q30 0 30 '+(Math.sign(ly-y)*18)+' L'+(x+30)+' '+ly+' H'+(u-30)+' V'+(v+Math.sign(ly-v)*18)+' Q'+(u-30)+' '+v+' '+u+' '+v
   }
   lines+='<path d="'+path+'" stroke="'+color+'" stroke-width="2" fill="none"/><path d="M'+(u-13)+' '+(v-5)+'l9 5-9 5z" fill="'+color+'"/>'
   const short=flowLabels[d.when],width=short.length*7+18
   labels+='<g transform="translate('+lx+','+ly+')"><rect x="'+(-width/2)+'" y="-11" width="'+width+'" height="22" rx="10" stroke="'+color+'" fill="white"/><text y="4" text-anchor="middle" fill="'+color+'">'+short+'</text></g>'
  }
  for(const s of loopEnds(f)){
   const a=find(s.loop.to)
   if(!a)continue
   const x=s.x+W*.7,u=a.x+W*.3,y=s.y+H,v=a.y+H
   const level=Math.max(y,v,...steps.filter(t=>dependsOn(s,t)&&dependsOn(t,a)).map(t=>t.y+H))+41
   const dir=Math.sign(x-u)||1
   lines+='<path d="M'+x+' '+y+' V'+(level-12)+' q0 12 '+(-dir*12)+' 12 H'+(u+dir*12)+' q'+(-dir*12)+' 0 '+(-dir*12)+' -12 V'+(v+3)+'" stroke="#6747db" stroke-width="2.4" fill="none" stroke-dasharray="6 4"/><path d="M'+u+' '+(v+1)+'l-5 9h10z" fill="#6747db"/>'
   const short='↻ '+(s.loop.until==='yes'?'No · ':s.loop.until==='no'?'Sí · ':'')+'máx. '+s.loop.max
   labels+='<g transform="translate('+((x+u)/2)+','+level+')"><rect x="-40" y="-12" width="80" height="24" rx="12" fill="#6747db"/><text y="4" text-anchor="middle" fill="white">'+short+'</text></g>'
  }
  if(point&&wire)lines+='<path d="M'+(wire.x+W)+' '+(wire.y+H/2)+' L'+point.x+' '+point.y+'" fill="none" stroke="#6749df" stroke-width="2" stroke-dasharray="6 4"/>'
  edges.innerHTML=lines+labels
 }
 function paint(fit=false){
  cards.innerHTML=steps.map(s=>{
   const ok=flowActive(s.agent),choice=requiresDecision(s)||s.question.trim()
   return '<div class="flowNode'+(s===selected?' focus':'')+(wire===s?' wiring':'')+'" style="left:'+s.x+'px;top:'+s.y+'px">'+
    '<button class="flowBody" aria-label="Editar paso '+rank(s)+' · '+esc(s.title)+'"><span class="flowType">'+icon(choice?'flow':'tasks',14)+' '+(s.loop?'↻ Loop':choice?'Decisión':s.deps.length?'Tarea':'Inicio')+' · '+String(rank(s)).padStart(2,'0')+'</span>'+
    '<b>'+esc(s.title||'Sin nombre')+'</b><span class="flowWho">'+(ok?avatar(p.people[s.agent])+nameOf(s.agent):'<em>Asigna un agente</em>')+'</span></button>'+
    '<button class="flowPort" aria-label="Conectar desde el paso '+rank(s)+'" title="Conectar con otro paso">+</button></div>'
  }).join('')
  const n=new Set(steps.filter(s=>flowActive(s.agent)).map(s=>s.agent)).size
  $('#flowCount').textContent=flowCount(f)+' · '+n+(n===1?' agente':' agentes')
  cards.classList.toggle('connecting',!!wire)
  paintEdges();layout(fit)
 }
 function select(s,reveal=false){
  selected=s;wire=null;loopTab=false;note()
  paint();inspect()
  if(reveal)center(s)
 }
 function dependsOn(s,parent,seen=new Set()){
  if(s===parent)return true
  if(seen.has(s))return false
  seen.add(s)
  return s.deps.some(d=>dependsOn(find(d.from),parent,seen))
 }
 function connect(a,b){
  wire=null
  if(dependsOn(a,b)){
   paint();note('Esa conexión crea un ciclo. ')
   clearTimeout(feedback)
   const btn=document.createElement('button')
   btn.className='inline';btn.textContent='↻ Crear loop hasta el paso '+rank(b)
   btn.onclick=()=>openLoop(a,b)
   return hint.append(btn)
  }
  if(b.deps.some(d=>d.from===a.id)){paint();return note('La dependencia ya existe.',true)}
  b.deps.push({from:a.id,when:'success'})
  change();select(b,true);note('Conexión creada. Ajusta la condición en Dependencias.')
 }
 function add(parent){
  if(steps.length>=32)return note('El máximo es de 32 pasos.',true)
  const s=newFlowStep(steps.length+1,flowActive(selected.agent)?selected.agent:primary(p))
  if(parent){s.x=parent.x+DX;s.y=parent.y;s.deps.push({from:parent.id,when:'success'})}
  else{s.x=selected.x;s.y=selected.y+DY}
  while(steps.some(t=>Math.abs(t.x-s.x)<W+35&&Math.abs(t.y-s.y)<H+25))s.y+=DY
  steps.push(s);change();select(s);layout(true);center(s)
  $('#stepTitle').select()
 }
 function openLoop(s,target){
  selected=s;wire=null;loopTab=true
  if(!s.loop){
   const start=target||find(s.deps[0]?.from)||s
   s.loop=newLoop(start.id)
   if(!s.question.trim())s.question=loopQuestion
   change()
  }else if(target){s.loop.to=target.id;change()}
  paint(true);inspect()
 }
 function loopInspector(s){
  const cfg=s.loop
  const targets=steps.filter(t=>dependsOn(s,t))
  const num=(title,key,max,min=0)=>'<label>'+title+'<input type="number" id="loop-'+key+'" data-num="'+key+'" min="'+min+'" max="'+max+'" step="'+(key==='usd'?'0.000001':'1')+'" value="'+esc(cfg[key])+'"></label>'
  const choice=(title,key,opts)=>field(title,'loop-'+key,cfg[key],Object.entries(opts))
  const stall=!['count','human'].includes(cfg.until)
  const segment=steps.filter(t=>dependsOn(s,t)&&find(cfg.to)&&dependsOn(t,find(cfg.to)))
  const quick=cfg.until==='tests'?'Se ejecutarán todas las pruebas configuradas en la copia del agente de cierre. Debe tener permiso de pruebas.':
   cfg.until==='human'?'En Seguimiento podrás aprobar, rechazar o pedir cambios al equipo.':
   cfg.until==='count'?'Cada vuelta cuenta para el máximo, incluida la primera.':'Si no se cumple la condición, Sala repite el tramo indicado.'
  info.innerHTML='<div class="stepHeading"><b>↻ Loop · Paso '+rank(s)+'</b><button id="removeLoop">Quitar loop</button></div>'+
   '<button class="inline" id="backStep">← Editar '+esc(s.title)+'</button>'+
   '<label>Volver a<select id="loop-to" name="loop-to">'+(!segment.length?'<option value="">Elige otro inicio</option>':'')+targets.map(t=>'<option value="'+t.id+'" '+(cfg.to===t.id?'selected':'')+'>'+rank(t)+' · '+esc(t.title)+(s===t?' (este paso)':'')+'</option>').join('')+'</select></label>'+
   '<small>'+segment.length+' '+(segment.length===1?'paso':'pasos')+' por vuelta · Los demás esperan el resultado final si dependen del loop.</small>'+
   choice('Repetir hasta','until',loopGoals)+
   (['yes','no'].includes(cfg.until)?'<label>Pregunta de decisión<textarea rows="2" id="stepQuestion" maxlength="500">'+esc(s.question)+'</textarea></label>':'')+
   '<small>'+quick+' El loop no espera al jefe del agente. Lo cierra solo esta condición. Para que decida un jefe, pon su revisión como paso de cierre con una pregunta de sí o no.</small><div class="loopGrid">'+num('Máx. vueltas','max',32,2)+num('Minutos','minutes',10080)+num('Tokens','tokens',1e12)+num('Coste en USD','usd',1e6)+'</div>'+
   '<small>0 desactiva el límite opcional. Se comprueba antes de cada operación. Las consultas en curso pueden excederlo.</small>'+
   choice('Contexto entre vueltas','context',loopContext)+
   (stall?num('Vueltas sin progreso','stall',32)+'<small>Detecta revisiones o resultados de pruebas repetidos. 0 desactiva la detección.</small>'+
    (cfg.stall?choice('Si se atasca','onStall',loopActions):''):'')+
   '<button class="primary" id="doneLoop">Volver al paso</button>'
  info.scrollTop=0
  function clearQuestion(){
   if(!requiresDecision(s)&&s.question===loopQuestion)s.question=''
  }
  $('#removeLoop').onclick=()=>{delete s.loop;clearQuestion();change();select(s);layout(true)}
  $('#backStep').onclick=$('#doneLoop').onclick=()=>select(s)
  if($('#stepQuestion'))$('#stepQuestion').oninput=e=>{s.question=e.target.value;change()}
  for(const el of info.querySelectorAll('select,input')){
   const key=el.name.slice(5)||el.dataset.num
   el.oninput=()=>{
    cfg[key]=el.dataset.num?+el.value:el.value
    if(key==='until'){
     if(['yes','no'].includes(cfg.until)&&!s.question.trim())s.question=loopQuestion
     else clearQuestion()
    }
    change();paint()
   }
   if(['until','to','stall'].includes(key))el.onchange=()=>{
    const offset=info.scrollTop
    inspect();info.scrollTop=offset
    try{loopPlan(f)}catch(e){note(e.message,true)}
   }
  }
 }
 function insertBlock(s,sub){
  let items=[]
  if(sub){
   items=flowClone(sub.steps)
   const ids=new Map(items.map(t=>[t.id,uid()]))
   for(const t of items){
    t.id=ids.get(t.id)
    if(t.loop)t.loop.to=ids.get(t.loop.to)
    for(const d of t.deps)d.from=ids.get(d.from)
    if(!t.deps.length)t.deps.push({from:s.id,when:'success'})
   }
  }else{
   const expand=(lead,from)=>{
    for(const [i] of flowPeople())if(parentOf(i)===lead&&!items.some(t=>t.agent===i)&&i!==s.agent){
     const t=newFlowStep(steps.length+items.length+1,i)
     t.title=flowRole(i).slice(0,90)
     t.task='Resuelve tu parte del objetivo desde tu especialidad y resume la entrega para el equipo.'
     t.deps.push({from,when:'success'})
     items.push(t)
     expand(i,t.id)
    }
   }
   expand(s.agent,s.id)
   if(!items.length)return note('El agente de este paso no tiene subordinados activos.',true)
   const end=newFlowStep(steps.length+items.length+1,s.agent)
   end.title='Revisión del equipo'
   end.task='Integra los informes. Indica en el resumen las correcciones necesarias y cómo verificarlas.'
   end.deps=items.map(t=>({from:t.id,when:'success'}))
   items.push(end)
  }
  if(steps.length+items.length>32)return note('El bloque excede el máximo de 32 pasos.',true)
  steps.push(...items);change();arrange();select(items.at(-1));layout(true)
  note('Se añadieron '+items.length+' pasos editables. Revisa las instrucciones antes de ejecutar.')
 }
 function inspect(){
  const s=selected,ok=flowActive(s.agent)
  if(loopTab&&s.loop)return loopInspector(s)
  const deps=s.deps.map((d,k)=>{
   const a=find(d.from)
   return '<div class="flowDep"><div><button data-source="'+k+'">'+rank(a)+' · '+esc(a.title)+'</button><button class="icon" data-remove="'+k+'" title="Quitar dependencia" aria-label="Quitar dependencia">'+icon('close',15)+'</button></div>'+
    '<select data-rule="'+k+'" aria-label="Condición de '+esc(a.title)+'">'+Object.entries(flowRules).map(([v,label])=>'<option value="'+v+'" '+(v===d.when?'selected':'')+'>'+label+'</option>').join('')+'</select>'+
    (['yes','no'].includes(d.when)?'<label>Pregunta para el paso '+rank(a)+'<textarea rows="2" data-question="'+k+'" maxlength="500" placeholder="¿Cumple los requisitos?">'+esc(a.question)+'</textarea></label>':'')+'</div>'
  }).join('')
  const choices=steps.filter(t=>t!==s&&!s.deps.some(d=>d.from===t.id)&&!dependsOn(t,s))
  info.innerHTML='<div class="stepHeading"><b>Paso '+rank(s)+'</b><button id="dropStep" '+(steps.length===1?'disabled':'')+'>Eliminar paso</button></div>'+
   '<button class="loopEntry" id="stepLoop">↻ '+(s.loop?'Editar loop · '+s.loop.max+' vueltas':'Crear loop desde aquí')+'</button>'+
   '<label>Nombre del paso<input id="stepTitle" maxlength="90" value="'+esc(s.title)+'"></label>'+
   '<label>Agente<select id="stepAgent"><option value="">Sin asignar</option>'+flowPeople().map(([i,label])=>'<option value="'+i+'" '+(ok&&i===s.agent?'selected':'')+'>'+esc(label)+'</option>').join('')+'</select></label>'+
   (!ok?'<small class="flowError">Elige un agente activo'+(s.role?' para el rol '+esc(s.role):'')+'.</small>':'')+
   '<label>Instrucciones<textarea rows="4" maxlength="3000" id="stepTask" placeholder="Describe qué debe resolver y resumir este agente.">'+esc(s.task)+'</textarea></label>'+
   (requiresDecision(s)||s.question?'<label>Pregunta de decisión<textarea rows="2" id="stepQuestion" maxlength="500" placeholder="¿Cumple los requisitos?">'+esc(s.question)+'</textarea></label>':'')+
   '<div class="stepDeps"><b>Dependencias</b>'+
   (s.deps.length>1?field('Activar cuando se cumplan','flowJoin',s.join,[['all','Todas las condiciones'],['any','Al menos una condición']])+'<small>Espera a que se resuelvan todas las entradas.</small>':'')+
   (deps||'<small>Este paso puede empezar al iniciar el flujo.</small>')+
   (choices.length?'<select id="newDependency" aria-label="Añadir dependencia"><option value="">＋ Añadir dependencia</option>'+choices.map(t=>'<option value="'+rank(t)+'">'+rank(t)+' · '+esc(t.title)+'</option>').join('')+'</select>':'')+
   '</div><button class="inline" id="nextStep">'+icon('plus',15)+'Añadir paso siguiente</button>'+
   '<details class="blockOptions"><summary>Equipo, subflujo y memoria</summary>'+
   '<button class="inline" id="insertTeam">＋ Añadir rama del organigrama</button>'+
   '<small>Despliega a los subordinados activos de este agente y añade una revisión conjunta.</small>'+
   (p.flows.length?'<label>Insertar subflujo<select id="insertFlow"><option value="">Elegir flujo guardado…</option>'+p.flows.map((t,k)=>'<option value="'+k+'">'+esc(t.name)+'</option>').join('')+'</select></label><small>Se añade una copia editable después de este paso.</small>':'')+
   '<label class="check"><input type="checkbox" id="stepRecall" '+(s.recall===false?'':'checked')+'> Consultar memoria si el encargo lo permite</label></details>'
  info.scrollTop=0
  $('#stepLoop').onclick=()=>openLoop(s)
  $('#insertTeam').onclick=()=>insertBlock(s)
  if($('#insertFlow'))$('#insertFlow').onchange=e=>{if(e.target.value)insertBlock(s,p.flows[+e.target.value])}
  $('#stepRecall').onchange=e=>{s.recall=e.target.checked;change()}
  $('#stepTitle').oninput=e=>{s.title=e.target.value;change();paint()}
  $('#stepTask').oninput=e=>{s.task=e.target.value;change()}
  $('#stepAgent').onchange=e=>{s.agent=+e.target.value||null;change();paint();inspect()}
  if($('#stepQuestion'))$('#stepQuestion').oninput=e=>{s.question=e.target.value;change();paint()}
  if($('#newDependency'))$('#newDependency').onchange=e=>{if(e.target.value)connect(steps[+e.target.value-1],s)}
  const join=info.querySelector('[name=flowJoin]')
  if(join)join.onchange=()=>{s.join=join.value;change()}
  function redrawRules(){
   const scroll=info.scrollTop
   change();paint();inspect()
   info.scrollTop=scroll
  }
  for(const b of info.querySelectorAll('[data-source]'))b.onclick=()=>select(find(s.deps[b.dataset.source].from),true)
  for(const b of info.querySelectorAll('[data-remove]'))b.onclick=()=>{s.deps.splice(+b.dataset.remove,1);redrawRules()}
  for(const b of info.querySelectorAll('[data-rule]'))b.onchange=()=>{s.deps[b.dataset.rule].when=b.value;redrawRules()}
  for(const b of info.querySelectorAll('[data-question]'))b.oninput=()=>{find(s.deps[b.dataset.question].from).question=b.value;change();paint()}
  $('#nextStep').onclick=()=>add(s)
  $('#dropStep').onclick=()=>{
   if(steps.length<=1||!confirm('¿Eliminar este paso y sus conexiones? Los pasos sin dependencias empezarán al inicio.'))return
   for(const t of outgoing(s))t.deps=t.deps.filter(d=>d.from!==s.id)
   for(const t of loopEnds(f))if(t.loop.to===s.id)delete t.loop
   steps.splice(steps.indexOf(s),1);change();select(steps[0],true)
  }
 }
 function nodeOf(el){
  const node=el?.closest('.flowNode')
  return node?steps[Array.from(cards.children).indexOf(node)]:null
 }
 function localPoint(e){
  const r=board.getBoundingClientRect()
  return {x:(e.clientX-r.left)/scale,y:(e.clientY-r.top)/scale}
 }
 board.onpointerdown=e=>{
  const s=nodeOf(e.target)
  if(!s||e.button!==0||!e.isPrimary)return
  const port=!!e.target.closest('.flowPort')
  if(port)wire=wire===s?null:s
  drag={id:e.pointerId,s,port,start:localPoint(e),x:s.x,y:s.y}
  board.setPointerCapture(e.pointerId)
  if(port){paint();note()}
 }
 board.onpointermove=e=>{
  if(!drag||drag.id!==e.pointerId)return
  const pt=localPoint(e),dx=pt.x-drag.start.x,dy=pt.y-drag.start.y
  if(!drag.moved&&Math.hypot(dx,dy)*scale<4)return
  drag.moved=true
  if(wire)return paintEdges(pt)
  if(drag.port)return
  const s=drag.s
  s.x=Math.max(22,Math.round((drag.x+dx)/4)*4)
  s.y=Math.max(22,Math.round((drag.y+dy)/4)*4)
  card(s).style.left=s.x+'px';card(s).style.top=s.y+'px'
  paintEdges()
 }
 board.onpointerup=e=>{
  if(!drag||drag.id!==e.pointerId)return
  const {s,port,moved}=drag
  drag=null
  if(wire){
   const target=nodeOf(document.elementFromPoint(e.clientX,e.clientY))
   if(target&&(target!==wire||!port))connect(wire,target)
   else {paintEdges();note()}
  }else if(!port){
   if(moved)change()
   select(s)
  }
 }
 board.onpointercancel=()=>{drag=null;wire=null;paint();note()}
 board.onclick=e=>{
  if(e.detail!==0)return
  const s=nodeOf(e.target)
  if(!s)return
  if(e.target.closest('.flowPort')){wire=wire===s?null:s;paint();note()}
  else if(wire)connect(wire,s)
  else select(s)
 }
 function validate(){
  f.name=$('#flowName').value.trim()
  if(!f.name){$('#flowName').focus();note('Escribe un nombre para el flujo.',true);return false}
  for(const s of steps){
   const field=!s.title.trim()?'#stepTitle':!flowActive(s.agent)?'#stepAgent':!s.task.trim()?'#stepTask':requiresDecision(s)&&!s.question.trim()?'#stepQuestion':null
   if(field){select(s,true);$(field).focus();note('Completa '+({'#stepTitle':'el nombre','#stepAgent':'el agente','#stepTask':'las instrucciones','#stepQuestion':'la pregunta de decisión'})[field]+' del paso '+rank(s)+'.',true);return false}
  }
  for(const s of loopEnds(f)){
   const l=s.loop
   if(!Number.isInteger(l.max)||l.max<2||l.max>32||!Number.isInteger(l.stall)||l.stall<0||l.stall>32||
      !Number.isInteger(l.minutes)||l.minutes<0||l.minutes>10080||!Number.isInteger(l.tokens)||l.tokens<0||l.tokens>1e12||
      !Number.isFinite(l.usd)||l.usd<0||l.usd>1e6||(l.usd>0&&l.usd<.000001)){
    openLoop(s);note('Revisa los límites. Usa entre 2 y 32 vueltas y valores no negativos.',true);return false
   }
  }
  try{loopPlan(f)}catch(e){note(e.message,true);return false}
  return project===id
 }
 function persist(){
  if(!validate())return false
  index??=p.flows.length
  p.flows[index]=flowClone(f)
  save();dirty=false;$('#saveFlow').textContent='Guardado';note('Flujo guardado en '+projectName()+'.')
  return true
 }
 $('#templateFlow').onclick=()=>{
  if(!validate())return
  edit('Guardar como plantilla',field('Nombre de la plantilla','name',f.name)+
   '<small>Guarda los pasos, roles, posiciones, instrucciones y condiciones. Revisa si el texto incluye datos del proyecto. Se excluyen agentes concretos, permisos, conversaciones y memoria.</small>',({name})=>{
    const list=flowLibrary()
    const pos=list.findIndex(t=>t.name.toLowerCase()===name.toLowerCase())
    if(pos>=0&&!confirm('¿Reemplazar la plantilla «'+name+'»?'))return false
    const keys=new Map(steps.map((s,k)=>[s.id,'p'+(k+1)]))
    const template=steps.map(s=>({id:keys.get(s.id),title:s.title,task:s.task,question:s.question,role:flowRole(s.agent),
     loop:s.loop&&{...s.loop,to:keys.get(s.loop.to),advisors:undefined},recall:s.recall,join:s.join,x:s.x,y:s.y,deps:s.deps.map(d=>({from:keys.get(d.from),when:d.when}))}))
    list[pos>=0?pos:list.length]={name,steps:template}
    write('flowTemplates',list)
    note('Plantilla guardada para todos tus proyectos.')
   })
 }
 $('#saveFlow').onclick=persist
 $('#runFlow').onclick=()=>{if(linked&&persist()){box.close();launchFlow(f)}else if(!linked)note('Abre Sala con Abrir.command para ejecutar el flujo.',true)}
 $('#flowName').oninput=change
 $('#addStep').onclick=()=>add()
 $('#addLoop').onclick=()=>openLoop(selected)
 $('#arrangeFlow').onclick=()=>{arrange();change();paint(true)}
 $('#fitFlow').onclick=()=>layout(true)
 function zoom(by){scale=Math.min(1.6,Math.max(.35,scale+by));layout();center(selected)}
 $('#zoomIn').onclick=()=>zoom(.1)
 $('#zoomOut').onclick=()=>zoom(-.1)
 function exit(){
  if(dirty&&!confirm('¿Cerrar el editor y descartar los cambios sin guardar?'))return
  box.close();flowsPage()
 }
 $('#flowBack').onclick=exit
 box.oncancel=e=>{e.preventDefault();if(wire){wire=null;paint();note()}else exit()}
 let lastWidth=viewport.clientWidth
 const observer=new ResizeObserver(()=>{
  const resize=lastWidth!==viewport.clientWidth
  lastWidth=viewport.clientWidth
  layout(resize)
 })
 box.onclose=()=>{observer.disconnect();clearTimeout(feedback)}
 observer.observe(viewport)
 if(index==null&&(!source||steps.every(s=>s.x===48&&s.y===58)))arrange()
 paint(true);inspect();note()
}
