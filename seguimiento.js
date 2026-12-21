// El plan conserva los números originales. El actor 1 es Tommy y el primer perfil es el 2.
function routeJob(i){
 if(i<1||roomIndex!==null)return
 return filmJobs.find(j=>j.id===id&&j.approved)||filmJobs.find(j=>i===1&&j.origin===id&&!j.approved&&j.stage==='proposal')
}
function canGuide(j,i){
 return j?.approved&&(['methods','team','submit'].includes(j.stage)||i===1&&['delivery','design','pilot','review'].includes(j.stage))
}
function coordinationStatus(i){
 const job=routeJob(i)
 if(!job||!filmBusy(job))return ''
 if(i===1)return job.progress
 if(job.stage!=='methods')return ''
 const latest=job.journal?.filter(e=>e.tag==='En curso').at(-1)
 if(latest?.author===i)return 'Preparando mi propuesta'
 if(job.journal?.some(e=>e.agent===i&&e.tag==='Método aprobado'))return 'Método aprobado'
 return 'Esperando revisión y coordinación'
}
function agentInfoButton(i){
 const j=routeJob(i)
 if(!j)return ''
 return '<button class="routeButton" onclick="agentRoute(current)">Info y flujo</button>'+
 (canGuide(j,i)?'<button onclick="routeNote(current)">Dar indicación</button>':'')
}
function routeNote(i){
 const j=routeJob(i)
 if(!canGuide(j,i))return
 sheet('Indicación para '+p.people[i].name,'<label>Se aplicará a partir de la próxima consulta '+(i===1?'de Tommy y su equipo':'de este agente')+'. Las llamadas en curso no se interrumpen.<textarea id="routeNote" rows="5" maxlength="1000" required></textarea></label><button type="submit" class="primary">Enviar indicación</button>')
 const note=$('#routeNote')
 note.focus()
 form.onsubmit=async e=>{
  e.preventDefault()
  const send=form.querySelector('button[type=submit]')
  if(!note.value.trim()||send.disabled)return
  send.disabled=true
  try{
   await filmRequest('guide',{id:j.id,agent:i,note:note.value.trim()})
   if(note.isConnected)modal.close()
   await filmRefresh()
  }catch(err){alert(err.message);send.disabled=false}
 }
}
function decisionTimeline(push){
 if(roomIndex!==null||current<1)return
 for(const j of filmJobs){
  if(j.id!==id&&!(j.origin===id&&current===1))continue
  for(const e of j.journal||[]){
   if(j.id!==id&&e.agent!==1||current!==1&&e.author!==current&&e.agent!==current)continue
   if(p.people[e.author])push(e,line(e.author,e.at,e.body,e.tag+(j.id!==id?' · '+j.name:'')))
  }
 }
}
function routeRun(j){
 return p.runs.find(r=>r.key===j.runs.at(-1)?.key)
}
function routeStatus(j,n){
 const r=routeRun(j),key='s'+n
 const log=r?.events.filter(e=>e.step===key&&['task','start','report','loop','error'].includes(e.kind))||[]
 const last=log.at(-1),round=r?.loops?.[key]?.iteration||last?.iteration||1
 const state=r?.steps?.[key]?.status
 const label=({success:'Entregado',skipped:'Omitido',failure:'Incidencia',running:'En curso',queued:'En cola'})[state]||
  ({task:'En cola',start:'En curso',report:last?.decision==='no'?'En revisión':'Entregado',error:'Error',loop:'Revisión'})[last?.kind]
 const limit=j.plan.pasos[n-1].vueltas||1
 return label?label+' · '+round+'/'+limit:limit===1?'Un solo pase':'Máx. '+limit+' vueltas'
}
function routeGraph(j){
 const {pasos,equipo}=j.plan,depth=[],columns=[]
 for(const s of pasos){
  const level=s.depende.length?1+Math.max(...s.depende.map(n=>depth[n-1])):0
  if(!Number.isFinite(level))return '<p>Revisa las dependencias de los pasos.</p>'
  depth.push(level);columns[level]=(columns[level]||0)+1
 }
 const rows=Math.max(...columns),height=rows*142,width=columns.length*234-26,used=columns.map(()=>0)
 const nodes=depth.map(d=>({x:d*234+10,y:22+142*(used[d]+++(rows-columns[d])/2)}))
 let paths='',cards=''
 pasos.forEach((s,i)=>{
  const {x,y}=nodes[i],a=equipo[s.agente-1]
  for(const n of s.depende){
   const b=nodes[n-1],left=b.x+188
   paths+=`<path d="M${left} ${b.y+52} C${left+26} ${b.y+52},${x-26} ${y+52},${x-3} ${y+52} m-6 -4 l6 4 -6 4"/>`
  }
  if(s.vueltas>1)paths+=`<path class="routeLoop" d="M${x+147} ${y} v-13 h-107 v12 m-4 -5 l4 5 4 -5"/>`
  cards+=`<button type="button" class="routeNode" style="left:${x}px;top:${y}px" data-actor="${s.agente+1}" title="${esc(s.titulo+' · '+(s.control||''))}"><small>${i+1} · ${esc(a?.nombre||'')}</small><strong>${esc(s.titulo)}</strong><small>${s.vueltas>1?'↻ ':''}${routeStatus(j,i+1)}</small></button>`
 })
 return `<div class="routeScroll" tabindex="0"><div class="routeCanvas" style="width:${width}px;height:${height}px"><svg aria-hidden="true" width="${width}" height="${height}">${paths}</svg>${cards}</div></div>`
}
function routePanel(j,i=1){
 const plan=j.plan,who=[{nombre:'Tommy Tomato',tokens:plan.tokensTommy},...plan.equipo],a=who[i-1]
 if(!a)return '<p>Este perfil no forma parte del plan inicial.</p>'
 const methods=j.methods||{},item=methods[i],total=who.reduce((v,m)=>v+(m.tokens||0),0)
 const steps=plan.pasos.map((s,k)=>({...s,n:k+1})).filter(s=>i===1||s.agente===i-1)
 const max=steps.reduce((v,s)=>v+(s.vueltas||1),0)
 const selector=who.map((m,k)=>`<option value="${k+1}" ${k===i-1?'selected':''}>${esc(m.nombre)} · ${count(m.tokens||0)} tokens${!k?' · General':methods[k+1]?.approved?' · Aprobado':''}</option>`).join('')
 const r=routeRun(j)
 const details=steps.map(s=>{
  const own=(i===1?methods[s.agente+1]:item)?.proposal?.pasos.find(t=>t.numero===s.n)
  const actions=[...(own?own.acciones:[s.tarea]),...(s.blender?['Ejecutar Python en Blender','Ver el render y corregir · hasta 3 ejecuciones']:[]),'Visto bueno de '+(who[who[s.agente]?.jefe]?.nombre||'Tommy Tomato')]
  const history=(r?.events||[]).filter(e=>e.step==='s'+s.n&&e.kind==='report').map(e=>
   '<p><b>Pase '+(e.iteration||1)+(e.decision==='no'?' · Revisar':e.decision==='yes'?' · Cumple':'')+'</b> · '+esc(e.choice||e.summary)+'</p>').join('')
  return `<details class="routeStep" ${i!==1?'open':''}><summary>${s.n}. ${esc(s.titulo)} · ${routeStatus(j,s.n)}</summary>
  <small>${s.blender?'Blender · ':''}${esc(who[s.agente]?.nombre||'')} · ${s.depende.length?'Después de '+s.depende.join(', '):'Inicio independiente'}</small>
  <div class="routeActions">${actions.map(v=>'<span>'+esc(v)+'</span>').join('')}</div>
  ${own?'<p><b>Decisión</b> · '+esc(own.decision)+'</p><p><b>Prueba</b> · '+esc(own.prueba)+'</p>':''}
  <p><b>${s.vueltas>1?'↻ ':''}Control</b> · ${esc(s.control||'Revisión de la entrega')}</p>${history}</details>`
 }).join('')
 const personal=`<p><b>${esc(a.rol||'')} · ${esc(a.proveedor||'')} / ${esc(a.modelo||'predeterminado')}</b><br>${esc(a.motivo||'')}<br>${esc(a.razonModelo||'')}</p>
 <p>${esc(item?.proposal?.resumen||'Plan de Tommy. Falta la propuesta del agente.')}</p>
 ${item?.revision?'<p><b>Corrección de Tommy</b> · '+esc(item.revision)+'</p>':''}
 ${item?.approved?'<p><b>Aprobado por Tommy</b> · '+esc(item.review)+'</p>':''}`
 return `<div class="routePlan"><div class="routeHead"><b>${i===1?'Flujo del equipo':'Proceso de '+esc(a.nombre)}</b><span>${count(i===1?total:a.tokens||0)} tokens estimados · ${max} pases máx.</span></div>
 <select aria-label="Proceso por agente" onchange="switchRoute(this,+this.value)">${selector}</select>
 ${id===j.id&&p.people[i]?'<small>'+esc(j.progress)+' · '+count(totals(i).total)+' tokens registrados de '+esc(a.nombre)+'</small>':''}
 ${i===1?`<p>${esc(plan.estrategia||'')}</p><small>Propuestas individuales → revisión de Tommy → tareas → entrega${plan.video?' y control del piloto':''}</small>${routeGraph(j)}
 <div class="routePeople">${who.map((m,k)=>`<button type="button" data-actor="${k+1}">${esc(m.nombre)} · ${count(m.tokens||0)}${methods[k+1]?.approved?' ✓':''}</button>`).join('')}</div>`:personal}
 <small>Quién da el OK · En cada pase el autor trabaja y se autocorrige. En Blender ve su render y puede corregirlo hasta tres veces. Cuando está conforme, su jefe directo revisa y solo su visto bueno libera el paso. Tommy revisa a la jefatura. Un rechazo gasta una vuelta y, si se agotan, el paso se detiene con incidencia. Tú solo intervienes en la dirección visual y, si lo pides, en el piloto. Las estimaciones de tokens generan avisos. Solo un tope explícito pausa el trabajo.</small>
 ${details}</div>`
}
function showRoute(root,j,i=1){
 if(!root||!j.plan?.pasos)return
 root.job=j;root.actor=i
 const old=root.querySelector('.routeScroll'),offset=[old?.scrollLeft||0,old?.scrollTop||0]
 const opened=[...root.querySelectorAll('.routeStep')].map(e=>e.open)
 root.innerHTML=routePanel(j,i)
 root.querySelector('.routeScroll')?.scrollTo(...offset)
 root.querySelectorAll('.routeStep').forEach((e,n)=>{if(opened[n]!=null)e.open=opened[n]})
 root.onclick=e=>{
  const el=e.target.closest('[data-actor]')
  if(el)switchRoute(el,+el.dataset.actor)
 }
}
function switchRoute(el,i){
 const root=el.closest('.routePlan').parentElement
 root.innerHTML=''
 showRoute(root,root.job,i)
 root.querySelector('select')?.scrollIntoView({block:'nearest'})
}
function previewRoute(j){
 const notice=$('#blenderNotice')
 const used=initiativeDraft.pasos.flatMap((s,k)=>s.blender?[k+1]:[])
 if(notice)notice.textContent=used.length?'Al aprobar autorizas Python generado en Blender en los pasos '+used.join(', ')+'. Se ejecutará en carpetas aisladas de macOS sin red ni acceso a tus documentos. Se guardarán el código, las vistas y las escenas.':'Ningún paso ejecutará código de Blender generado por agentes.'

 const root=$('#approvalDiagram')
 if(root)showRoute(root,{...j,plan:initiativeDraft},root.actor<=initiativeDraft.equipo.length+1?root.actor:1)
}
async function agentRoute(i){
 const j=routeJob(i)
 if(!j)return
 sheet('Información del encargo','<div id="liveAgentPlan">Cargando el plan…</div>')
 const root=$('#liveAgentPlan')
 root.key=j.id;root.actor=i
 await refreshAgentPlan()
}
async function refreshAgentPlan(){
 const root=$('#liveAgentPlan')
 if(!root||!modal.open||root.loading)return
 const ref=filmJobs.find(j=>j.id===root.key)
 if(!ref)return
 const stamp=ref.version+'-'+routeRun(ref)?.events.length
 if(stamp===root.stamp)return
 root.loading=true
 try{
  const fresh=root.job?.version===ref.version?root.job:await filmRequest('get',{id:ref.id})
  if(!fresh.plan?.pasos){root.textContent='Encargo anterior sin diagrama de decisiones.';return}
  showRoute(root,fresh,root.actor);root.stamp=stamp
 }catch(e){root.textContent=e.message}finally{root.loading=false}
}

let accountModels={codex:['gpt-6.3-astra','gpt-6.2-sol','gpt-6-luna'],claude:['sonnet','opus','haiku'],gemini:['auto','gemini-2.5-pro','gemini-2.5-flash']}
function modelChoices(provider,value,models=accountModels){
 const all=[...new Set([...(models[provider]||[]),...(value?[value]:[])])]
 return [['','Predeterminado de la cuenta'],...all.map(v=>[v,v])]
}
function listModels(provider,value,models=accountModels,suggested=''){
 return [...modelChoices(provider,value,models),[':custom','Otro identificador…']].map(([key,title])=>
  '<option value="'+esc(key)+'" '+(key===value?'selected':'')+'>'+esc(title)+(key&&key===suggested?' · propuesto por Tommy':'')+'</option>').join('')
}
function renderMedia(el,key,name){
 filmBlob(key,name).then(url=>{
  if(!el.isConnected)return URL.revokeObjectURL(url)
  el.onload=el.onerror=()=>URL.revokeObjectURL(url)
  el.src=url
 }).catch(()=>{el.alt='Muestra no disponible'})
}
async function previewPass(runIndex,eventIndex){
 const e=p.runs[runIndex]?.events[eventIndex]
 if(!e?.previews)return
 sheet('Blender · '+e.step+' · Pase '+(e.iteration||1),'<div class="renderGrid">'+e.previews.map((_,k)=>'<figure><img alt="Vista de Blender"><figcaption>Fotograma '+e.frames[k]+'</figcaption></figure>').join('')+'</div><button type="button" class="roster" id="sourcePass">Descargar Python</button> <button type="button" class="roster" id="scenePass">Descargar .blend</button>')
 const key=p.studio
 form.querySelectorAll('.renderGrid img').forEach((el,k)=>renderMedia(el,key,e.previews[k]))
 async function download(file){
  try{const a=document.createElement('a');a.download=file;a.href=await filmBlob(key,file);a.click();setTimeout(()=>URL.revokeObjectURL(a.href),30000)}
  catch(err){alert(err.message)}
 }
 $('#sourcePass').onclick=()=>download(e.script)
 $('#scenePass').onclick=()=>download(e.scene)
}
async function memoryGallery(root,key,options=false){
 try{
  const fresh=await filmRequest('get',{id:key})
  if(!root.isConnected)return
  const refs=fresh.refs?.filter(a=>a.preview)||[]
  if(!refs.length){root.remove();return}
  root.innerHTML='<details><summary>Referencias audiovisuales · '+refs.length+'</summary><small>'+
   (options?'Elige hasta cinco referencias para esta consulta. Codex recibe imágenes. Los demás proveedores reciben la lectura y los datos.':'Todos los agentes consultan las fichas de texto de estas referencias y la dirección visual aprobada, también en encargos y flujos de este proyecto. Codex puede pedir además la imagen o un fotograma concreto. El audio se analiza localmente.')+
   '</small><div class="renderGrid">'+refs.map(r=>'<figure><img alt="'+esc(r.name)+'"><figcaption>'+
   (options?'<input type="checkbox" class="attachReference" value="'+r.numero+'"> ':'')+esc(r.name)+(r.seconds?' · '+Math.round(r.seconds)+' s':'')+
   (r.bpmAprox?' · ≈'+r.bpmAprox+' BPM':'')+'</figcaption></figure>').join('')+'</div></details>'
  root.querySelectorAll('img').forEach((el,k)=>renderMedia(el,key,refs[k].preview))
 }catch{if(root.isConnected)root.textContent='No se pudo cargar la biblioteca visual.'}
}
if(linked)filmRequest('models').then(x=>{if(x.models)accountModels=x.models}).catch(()=>{})

