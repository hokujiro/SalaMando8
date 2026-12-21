// El navegador conserva los proyectos. El servidor conserva el punto de avance de cada encargo.
function stageRun(task,root=current,workflow=null){
 if(!linked)return alert('Abre Sala con Abrir.command para ejecutar tareas.')
 if(!task.trim()||task.length>3000)return alert('Escribe un objetivo de hasta 3000 caracteres.')
 if(p.runs.some(needsHistory))return alert('Espera a que se sincronicen los informes del proyecto.')
 const meeting=!workflow&&roomIndex!==null, room=meeting?p.rooms[roomIndex]:null
 const actors=workflow?new Set(workflow.steps.flatMap(s=>[s.agent,...(s.loop?.advisors||[])])):null
 const roots=meeting?room.members.filter(i=>i>0):[root]
 const bulletin=[...p.posts.map(m=>({...m,agent:0})),...p.runs.flatMap(r=>r.events.filter(e=>e.kind==='announcement'))]
  .sort((a,b)=>a.at-b.at).slice(-5).map(e=>p.people[e.agent].name+' · '+e.body.slice(0,600)).join('\n')
 const delegation=!meeting&&!workflow&&p.people.some((a,i)=>parentOf(i)===root&&a.status==='Activo')
 const boss=meeting||workflow?null:parentOf(root)
 const reviewer=boss>0&&present(boss)&&p.people[boss].status==='Activo'&&!active(boss)
 const launchProject=id
 const payload={key:uid(),projectKey:id,project:projectName(),idea:p.idea||'',task:task.trim(),roots,meeting}
 if(workflow)payload.workflow=workflow
 const agent=i=>{
  const a=p.people[i],cfg=settings(i)
  if(!i||!present(i)||a.status!=='Activo')throw Error('Selecciona agentes activos. Revisa el perfil de '+a.name+'.')
  if(active(i)||running?.i===i)throw Error(a.name+' tiene un encargo pendiente.')
  return {id:i,boss:parentOf(i)??0,name:a.name,role:cfg.role||a.role,provider:cfg.engine,model:cfg.model||'',style:cfg.style||'',directive:latest(i)?.body||'',memory:'',skills:cfg.skills.map(({name,body})=>({name,body}))}
 }
 const settingsHTML='<div class="runOptions'+(workflow?' flowOptions':'')+'" id="runOptions">'+
  field('Consultas en paralelo','parallel',4,[[1,'1 · En serie'],[2,'2'],[3,'3'],[4,'Hasta 4']])+
  (workflow?'':field('Correcciones por jefe','corrections',2,[[0,'Solo revisar'],[1,'1 ronda'],[2,'2 rondas'],[3,'3 rondas']]))+
  '<label>Máximo total<input id="callLimit" type="number" min="1" step="1" required></label></div>'
 sheet(workflow?'Ejecutar flujo':meeting?'Consultar al grupo':'Ejecutar encargo',
  (workflow?flowPreview(workflow,task):'<p class="runGoal">'+esc(payload.task)+'</p>')+
  (delegation?'<label class="check"><input type="checkbox" checked id="delegate"> Permitir que cada jefe delegue a su equipo</label>':'')+
  (reviewer?'<label class="check"><input type="checkbox" id="reviewer"> Pedir a '+nameOf(boss)+' que revise la entrega final</label>':'')+
  (bulletin?'<label class="check"><input type="checkbox" id="bulletin"> Incluir hasta cinco anuncios recientes de Equipo</label>':'')+
  memoryOptions()+(meeting?'':chatOptions(actors))+workspaceLaunch(meeting)+settingsHTML+spendOptions()+'<div id="participants"></div><small id="scope"></small>'+
  '<small class="resumeHint">Sala guarda el progreso en este Mac y reanuda el encargo al reiniciar. Solo se repiten consultas sin confirmar, hasta 4 en total. Pueden consumir cuota y cuentan para el máximo.</small>'+
  '<details class="inspect"><summary>Revisar datos y modelos</summary><pre></pre></details><div role="alert" id="runWarning"></div><div class="row"><button type="button" onclick="modal.close()">Cancelar</button><button type="button" class="primary grow" id="launch">Iniciar encargo</button></div>')
 const launch=$('#launch'),warning=$('#runWarning'),cap=$('#callLimit')
 function prepare(){
  launch.disabled=true;warning.textContent='';$('#participants').textContent='';$('.inspect pre').textContent=''
  try{
   const ids=new Set(actors||roots)
   if(workflow){
    payload.task=form.elements.flowGoal.value.trim()
    if(!payload.task||payload.task.length>3000)throw Error('Indica el objetivo de esta ejecución.')
   }
   if($('#delegate')?.checked)for(const leader of ids){
    p.people.forEach((a,i)=>{if(parentOf(i)===leader&&a.status==='Activo'){if(ids.has(i))throw Error('Revisa el ciclo en el organigrama.');ids.add(i)}})
   }
   if($('#reviewer')?.checked){payload.reviewer=boss;ids.add(boss)}
   else delete payload.reviewer
   if($('#bulletin')?.checked)payload.bulletin=bulletin
   else delete payload.bulletin
   configureChats(payload,ids)
   configureMemory(payload)
   configureSpend(payload)
   payload.agents=Array.from(ids,agent).concat((payload.guests||[]).map(i=>({...agent(i),memory:''})))
   if(!ids.size||payload.agents.length>40||roots.length>12)throw Error('Usa de 1 a 12 participantes directos y hasta 40 agentes en total.')
   const managers=workflow?0:new Set(payload.agents.filter(a=>ids.has(a.id)).map(a=>a.boss).filter(b=>ids.has(b)&&!meeting)).size
   payload.shareDeliveries=managers>0
   const toolCalls=configureTools(payload)
   $('#runOptions').hidden=!managers&&!toolCalls&&!workflow&&!payload.chatLimit&&!payload.memorySearch
   $('#runOptions').classList.toggle('soloBudget',!managers&&!workflow)
   payload.parallel=managers||workflow?+form.elements.parallel.value:1
   payload.corrections=managers?+form.elements.corrections.value:0
   if(workflow)for(const end of loopEnds(workflow)){
    if(end.loop.until!=='tests')continue
    const w=payload.workspace
    if(!w?.grants[end.agent]?.includes('test')||!w.tests?.length)throw Error('Activa la carpeta con pruebas y concede permiso de pruebas a '+p.people[end.agent].name+'.')
    if(w.tests.length>payload.toolLimit)throw Error('Amplía las operaciones por agente para ejecutar todas las pruebas.')
   }
   const max=(workflow?loopPlan(workflow).maximum:ids.size)+toolCalls+managers-(payload.reviewer?1:0)+payload.corrections*(ids.size-1+managers)+2*(payload.chatLimit||0)+payload.memorySearch
   const ceiling=max+4
   if(+cap.max!==ceiling){
    const custom=cap.max&&cap.value&&+cap.value!==+cap.max
    cap.max=ceiling;cap.value=custom?Math.min(+cap.value,ceiling):ceiling
   }
   if(!cap.validity.valid)throw Error('Elige un máximo de 1 a '+ceiling+' consultas.')
   payload.budget=+cap.value
   const normal=Math.min(payload.budget,max)
   $('#participants').innerHTML='<b>Hasta '+normal+' '+(normal===1?'consulta':'consultas')+'</b>'+(payload.budget>normal?' · '+(payload.budget-normal)+' de reserva para reinicios':'')+'<p>'+payload.agents.map(a=>esc(a.name)+' · '+brands[a.provider]+(a.model?' ('+esc(a.model)+')':'')).join(' &nbsp; / &nbsp; ')+'</p>'
   $('#scope').textContent='Puede consumir cuota. Cada responsable recibe su perfil, el objetivo, la idea y los anuncios del encargo. '+
    (workflow?'Los pasos comparten resúmenes, decisiones y errores de sus dependencias, incluso entre proveedores. Solo se ejecutan los pasos indicados.':managers?'Cada jefe recibe las entregas completas de sus subordinados, incluso entre proveedores. Si se alcanza un límite sin aprobación, verás una incidencia.':meeting?'La ronda sigue el orden del grupo y comparte los resúmenes anteriores.':'El informe aparecerá en el chat del responsable sin invocarlo.')+
    (payload.chatLimit?' Los participantes pueden intercambiar mensajes entre proveedores por iniciativa propia.':'')
   $('.inspect pre').textContent=JSON.stringify(payload,null,2)
   launch.disabled=false
  }catch(e){warning.textContent=e.message}
 }
 for(const el of form.querySelectorAll('input,select,textarea'))el.oninput=prepare
 prepare()
 launch.onclick=async()=>{
  prepare()
  if(launch.disabled||launchProject!==id)return
  launch.disabled=true
  const run={key:payload.key,at:Date.now(),title:payload.task,room:meeting?roomIndex:null,roots,events:[],persistent:true,metered:true,
    memoryMode:payload.memoryMode,memorySearch:payload.memorySearch,
    workflow:workflow&&flowSnapshot(workflow),chatLimit:payload.chatLimit,guests:payload.guests,
    parallel:payload.parallel,budget:payload.budget,corrections:payload.corrections,reviewer:payload.reviewer,
    agents:payload.agents.map(({id,name,boss,provider,model})=>({id,name,boss,provider,model}))}
  p.runs.push(run)
  const ready=Promise.all([syncSpendHistory(id,p),payload.memoryMode==='off'?null:syncMemories(id,p)])
  if(room)room.draft=''
  else if(!workflow&&p.people[root].draft.trim()===payload.task)p.people[root].draft=''
  save();modal.close();view()
  if(workflow)runDetail(p.runs.length-1)
  submitting.add(run.key)
  try{await ready;await request('/runs',payload)}
  catch(e){if(e.status)updateRun(launchProject,run.key,{done:true,failed:true,error:e.message,events:[]})}
  finally{submitting.delete(run.key);poll()}
 }
}

const needsHistory=r=>r.persistent&&r.done&&!r.error&&!runHistory.has(r.key)
const disconnected=new Set()
function updateRun(project,key,data){
 const entry=catalog.find(c=>c.key===project)
 if(!entry)return
 const q=stored(entry),run=q.runs.find(r=>r.key===key)
 if(!run||run.done&&!needsHistory(run))return
 const reconnect=disconnected.delete(key)
 if(!data.done&&data.events.length===run.events.length&&!reconnect&&!!run.suspended===!!data.suspended)return
 for(const e of data.events.slice(run.events.length)){
  if(e.to>0&&['report','correction','task','dialogue'].includes(e.kind)&&!(e.kind==='task'&&run.roots.includes(e.agent)))addRoom(q,[e.agent,e.to])
 }
 Object.assign(run,{suspended:false},data)
 if(run.persistent)runHistory.set(key,run.events)
 if(project!==id)write(project,q)
 else save()
 if(project===id||globalChat())redraw()
 if(project===id)refreshTasks()
 if(run.metered)refreshSpend()
}
async function syncRun(project,r){
 pending.add(r.key)
 try{
  const data=await request('/runs/'+r.key+'?after='+r.events.length)
  data.events=r.events.concat(data.events)
  updateRun(project,r.key,data)
 }
 catch(e){
  if(e.status===404)updateRun(project,r.key,{events:r.events,done:true,failed:true,error:'No se encontró el encargo en este servidor.'})
  else if(!disconnected.has(r.key)){
   disconnected.add(r.key)
   if(project===id){redraw();refreshTasks()}
  }
 }finally{pending.delete(r.key)}
}
async function poll(){
 if(!linked||!id)return
 const work=[]
 for(const c of catalog)for(const r of stored(c).runs){
  if((!r.done||needsHistory(r))&&!pending.has(r.key)&&!submitting.has(r.key))work.push([c.key,r])
 }
 work.reverse().sort((a,b)=>Number(!!a[1].done)-Number(!!b[1].done))
 for(const [key,r] of work){
  if(pending.size>=6)return
  syncRun(key,r)
 }
}
setInterval(poll,1300)
async function runControl(k,action){
 const run=p.runs[k]
 try{await request('/'+action,{key:run.key});poll()}
 catch(e){alert(e.status?e.message:'No se pudo confirmar la acción. Comprueba que Sala sigue abierta.')}
}
function stopRun(k){return runControl(k,'stop')}

const lastStep=(r,i)=>[...r.events].reverse().find(e=>e.agent===i&&!['usage','announcement','paused','resumed','skipped','memorized','memory_read'].includes(e.kind))
const busyStep=step=>['start','tool_start'].includes(step?.kind)
const working=r=>r.done?[]:r.agents.filter(a=>busyStep(lastStep(r,a.id)))
function stateOf(r){
 if(r.stopped)return 'Detenido'
 if(r.suspended)return 'Revisa el almacenamiento y reinicia Sala'
 if(disconnected.has(r.key))return 'Reconectando…'
 if(r.budgetHold)return 'En pausa por presupuesto'
 if(r.paused)return working(r).length?'Pausando…':'En pausa'
 if(!r.done&&Object.values(r.loops||{}).some(s=>s.status==='waiting'))return 'Esperando tu decisión'
 if(r.done)return r.failed?'Con incidencias':'Finalizado'
 return r.failed?'En curso con incidencias':'En curso'
}
function liveStatus(run,i){
 const last=lastStep(run,i)
 if(run.stopped||run.suspended||disconnected.has(run.key))return stateOf(run)
 if(run.paused&&!busyStep(last))return 'En pausa'
 if(!last)return run.done?'Sin intervención':i===run.reviewer?'Esperando entrega':'En espera'
 if(last.kind==='task'&&i===run.reviewer)return 'Esperando entrega'
 if(last.kind==='tool_start')return 'Ejecutando · '+last.body
 if(last.kind==='tool_request')return 'Operación en cola'
 if(last.kind==='tool')return 'Procesando resultado'
 if(last.kind==='memory_search')return 'Consultando memoria'
 if(last.kind==='dialogue')return last.reply?'Respuesta enviada':'Esperando respuesta'
 if(last.kind==='chat_error')return 'Consulta fallida'
 if(last.kind==='continue')return 'Continuando'
 if(last.kind==='start'&&last.phase==='consulta')return 'Respondiendo a un agente'
 const phase={'cierre':'Sintetizando informes','revisión':'Revisando entregas','corrección':'Corrigiendo','reunión':'En reunión'}
 return ({plan:'Esperando informes',review:'Esperando correcciones',start:phase[last.phase]||'Trabajando',report:last.revised?'Corrección enviada':'Informe enviado',error:'Incidencia',task:'En cola',correction:'Corrección en cola',recovery:'Reanudando'})[last.kind]||stateOf(run)
}
function controls(r,k){
 if(r.done)return ''
 return '<button type="button" onclick="stopRun('+k+')">Detener</button>'+
  (r.persistent?'<button type="button" data-control onclick="runControl('+k+',this.dataset.action)" data-action="'+(r.paused?'resume':'pause')+'">'+(r.paused?'Reanudar':'Pausar')+'</button>':'')
}
function pinnedRun(r,k){
 const step=[...r.events].reverse().find(e=>e.agent===current&&(['task','correction'].includes(e.kind)||e.phase==='consulta'))
 const names=working(r).map(a=>a.name)
 const text=names.length&&!r.paused&&!disconnected.has(r.key)?names.join(', '):stateOf(r)
 return '<div class="row runStrip"><b class="grow">'+icon('clock',14)+' '+esc(text)+' · '+esc(r.workflow?r.workflow.name+' · ':'')+esc(step?.body||r.title)+'</b>'+controls(r,k)+'<button type="button" class="runMore" onclick="runDetail('+k+')">Seguimiento</button></div>'
}
const taskChat=r=>ib('chat','Abrir chat',r.room!=null?'openRoom('+r.room+')':'chat('+r.roots[0]+')')
function taskRows(){
 return [...p.runs].reverse().map((r,n)=>{
  const k=p.runs.length-1-n
  return '<div class="item runItem"><button type="button" class="grow" onclick="runDetail('+k+')">'+esc(r.title)+'<small>'+(r.workflow?esc(r.workflow.name):r.roots.map(nameOf).join(', '))+' · '+esc(stateOf(r))+'</small><span>Ver seguimiento →</span></button>'+taskChat(r)+'</div>'
 }).join('')+p.jobs.map((j,k)=>'<button type="button" class="item" onclick="job('+k+')">'+task(k)+' · '+esc(phase(j.state))+'</button>').join('')+(!p.runs.length&&!p.jobs.length?'<p>Aún no hay tareas. Elige un agente para enviarle un objetivo.</p>':'')
}
function taskList(){
 sheet('Tareas del proyecto','<p>'+esc(projectName())+'</p><div id="taskRows">'+taskRows()+'</div><button type="button" class="primary" onclick="newTask()">Nueva tarea</button>')
}
function refreshTasks(){
 if(!modal.open)return
 if($('#taskRows'))$('#taskRows').innerHTML=taskRows()
 const detail=$('#runDetail')
 if(detail){
  const notes=[...detail.querySelectorAll('.loopControls')].map(el=>{
   const t=el.previousElementSibling
   return [el.dataset.ticket,t.value,t===document.activeElement,t.selectionStart,t.selectionEnd]
  })
  const opened=Array.from(detail.querySelectorAll('details[data-step][open]'),el=>el.dataset.step)
  detail.innerHTML=runContent(+detail.dataset.index)
  for(const [ticket,value,focus,start,end] of notes){
   const t=detail.querySelector('.loopControls[data-ticket="'+ticket+'"]')?.previousElementSibling
   if(t){t.value=value;if(focus){t.focus();t.setSelectionRange(start,end)}}
  }
  showTaskSpend(p.runs[+detail.dataset.index])
  for(const item of detail.querySelectorAll('details[data-step]'))item.open=opened.includes(item.dataset.step)
 }
}
function runDetail(k){
 sheet('Seguimiento','<div id="runDetail" data-index="'+k+'">'+runContent(k)+'</div><button type="button" class="inline" onclick="taskList()">← Tareas del proyecto</button>')
 showTaskSpend(p.runs[k])
}
function runContent(k){
 const r=p.runs[k]
 const names=i=>esc(r.agents.find(a=>a.id===i)?.name||'')
 const total=r.events.reduce((s,e)=>s+(e.usage?.total||0),0)
 const rows=r.agents.map(a=>{
  const last=lastStep(r,a.id)
  const detail=[...r.events].reverse().find(e=>e.agent===a.id&&['task','correction','error'].includes(e.kind))
  return '<button type="button" class="item" onclick="chat('+a.id+')">'+avatar(p.people[a.id])+'<span class="grow">'+names(a.id)+'<small>'+esc(detail?.body||a.model||brands[a.provider])+'</small></span><span class="step '+(busyStep(last)?'doing':last?.kind==='error'?'issue':'')+'">'+esc(liveStatus(r,a.id))+'</span></button>'
 }).join('')
 const log=r.events.map(e=>{
  if(['memory_read','memorized','memory_search'].includes(e.kind))return memoryLog(e,names,k)
  if(['dialogue','chat_error','skipped'].includes(e.kind))return flowLog(e,names)
  if(e.kind==='tool')return '<div class="stepLog"><small>'+shortTime(e.at)+' · '+names(e.agent)+'</small>'+toolLog(e)+'</div>'
  const label={loop:'Loop',advice:'Orientación',plan:'Plan',report:e.revised?'Entrega corregida':'Entrega',error:'Incidencia',review:e.decision==='aprobar'?'Aprobación':'Revisión',correction:'Corrección '+e.round,recovery:'Recuperación',paused:'Pausa',resumed:'Reanudación',stopped:'Cancelación'}[e.kind]
  if(!label)return ''
  const author=e.kind==='correction'?names(e.to)+' → '+names(e.agent):['paused','resumed','stopped'].includes(e.kind)?'Sala':names(e.agent)
  const step=r.workflow?.steps.find(s=>s.id===e.step)
  return '<div class="stepLog"><small>'+shortTime(e.at)+' · '+author+(step?' · '+esc(step.title):'')+(e.iteration?' · Vuelta '+e.iteration:'')+'</small><b>'+label+'</b> · '+esc(e.summary||e.body)+'</div>'
 }).reverse().join('')
 return '<div class="row"><b class="grow">'+esc(stateOf(r))+'</b>'+controls(r,k)+taskChat(r)+'</div>'+
  '<p class="runGoal">'+esc(r.title)+'</p><div class="runStats">'+(r.budget?'<span><b>'+(r.calls||0)+' / '+r.budget+'</b> consultas</span><span><b>'+working(r).length+' / '+r.parallel+'</b> en paralelo</span>':'')+'<span><b>'+count(total)+'</b> tokens</span></div>'+
  (r.budgetHold?'<p class="spHold">'+esc(r.budgetHold.reason)+' Ajusta el presupuesto y pulsa Reanudar.</p>':'')+
  (linked&&!r.error?'<button type="button" class="inline" onclick="consumption(\'task\',p.runs['+k+'].key)">'+icon('bars',16)+'<b id="taskCost"></b>Ver coste y presupuesto</button>':'')+
  (r.recoveries?'<small>Recuperaciones tras reinicio · '+r.recoveries+'. El uso de las consultas interrumpidas puede faltar.</small>':'')+
  (r.error?'<p class="issue">'+esc(r.error)+'</p>':'')+memoryStatus(r)+flowProgress(r,names)+reviewLinks(r,k)+'<h3>Equipo</h3>'+rows+(log?'<h3>Actividad</h3>'+log:'')
}
