// El historial de cada proyecto se importa una vez por sesión. La clave de la consulta
// es estable para que abrir otra pestaña o reiniciar el servidor no duplique el gasto.
const spendImports=new Map()
async function syncSpendHistory(project,q){
 if(!linked)return
 if(spendImports.has(project))return spendImports.get(project)
 const items=[]
 for(const r of q.runs){
  if(!r.done||r.error||r.metered||!/^[a-f0-9-]{36}$/.test(r.key))continue
  const legacy=r.persistent?undefined:r.events.filter(e=>e.kind==='usage')
   .map(({agent,at,usage})=>({kind:'usage',agent,at:at||r.at||0,usage}))
  items.push({key:r.key,at:r.at||0,flow:!!r.workflow,meeting:r.room!=null,legacy,
   agents:r.agents.map(({id,provider,model})=>({id,provider,model:model||''}))})
 }
 q.people.forEach((a,agent)=>a.messages.forEach((m,k)=>{
  if(agent&&m.provider&&!m.spendKey)items.push({quick:true,key:`old-${agent}-${k}`,agent,at:m.at||0,
   provider:brands[m.engine]?m.engine:'claude',model:m.model||'',usage:m.usage})
 }))
 const job=(async()=>{
  let batch=[],bytes=0
  for(const item of items){
   const size=new Blob([JSON.stringify(item)]).size
   if(batch.length&&(bytes+size>500000||batch.length>=100)){
    await request('/spend',{action:'import',project,items:batch})
    batch=[];bytes=0
   }
   batch.push(item);bytes+=size
  }
  if(batch.length)await request('/spend',{action:'import',project,items:batch})
 })()
 spendImports.set(project,job)
 try{await job}catch(e){spendImports.delete(project);throw e}
}

const nanoUSD=1e9
const spendMoney=n=>Number(n/nanoUSD).toLocaleString('es-ES',{minimumFractionDigits:2,maximumFractionDigits:n>0&&n<1000000?9:6})+' USD'
const spendDate=n=>n?new Date(n).toLocaleString('es-ES',{day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'}):'Sin fecha'
const spendProjects=()=>catalog.map(c=>c.key)
const spendProject=k=>catalog.find(c=>c.key===k)
const spendConfig=(l={},task=false)=>`<div class="spFields">
 <label>Tokens<input type="number" name="spendTokens" min="1" step="1" max="1000000000000" placeholder="Sin límite" value="${l.tokens||''}"></label>
 <label>Coste en USD<input type="number" name="spendUsd" min="0.000000001" step="any" max="1000000" placeholder="Sin límite" value="${l.amount?l.amount/nanoUSD:''}"></label>
 <label>Avisar al llegar al (%)<input type="number" name="spendWarn" min="1" max="99" step="1" required value="${l.warn||80}"></label>
 ${task?'':field('Periodo','spendCycle',l.period||'all',[['all','Acumulado'],['month','Cada mes']])}
 </div><label class="check"><input type="checkbox" name="spendPause" ${l.pause?'checked':''}> Pausar al agotar un límite o si faltan datos para comprobarlo</label>
 <small>Los avisos aparecen en Sala. La pausa se aplica antes de la siguiente consulta. Las consultas en curso pueden superar el límite.</small>`
function spendOptions(){
 return '<details id="spendOptions"><summary>Presupuesto de la tarea</summary>'+spendConfig({},true)+'</details>'
}
function spendValues(){
 const f=form.elements
 for(const el of [f.spendTokens,f.spendUsd,f.spendWarn]){
  if(!el.validity.valid)throw Error('Revisa el presupuesto. Usa límites positivos y un aviso entre el 1 y el 99 %.')
 }
 return {tokens:+f.spendTokens.value,usd:f.spendUsd.value||0,warn:+f.spendWarn.value,
   pause:f.spendPause.checked,period:f.spendCycle?.value||'all'}
}
function configureSpend(payload){
 const limit=spendValues()
 delete payload.spendLimit
 if(limit.tokens||limit.usd)payload.spendLimit=limit
 else if(limit.pause)throw Error('Indica un límite de tokens o USD para activar la pausa.')
}
function spendTitle(q,key){
 const run=q.runs.find(r=>r.key===key)
 if(run)return run.title
 for(const job of filmJobs){
  const c=job.calls.find(c=>c.key===key)
  if(c)return job.name+' · '+c.title
 }
 for(const [i,a] of q.people.entries()){
  const m=a.messages.find((m,k)=>m.spendKey===key||m.provider&&key===`old-${i}-${k}`)
  if(m)return m.question||m.body
 }
 return 'Consulta '+key.slice(0,8)
}
function spendSubject(project,scope,subject){
 const c=spendProject(project),q=stored(c)
 return scope==='project'?c.name:scope==='agent'?q.people[+subject]?.name||'Agente '+subject:spendTitle(q,subject)
}
function spendAlert(a){
 const metric=a.metric==='tokens'?'tokens':'coste'
 const fmt=n=>a.metric==='tokens'?count(n)+' tokens':spendMoney(n)
 const label=a.level==='unknown'?'Faltan datos de '+metric:a.level==='full'?'Presupuesto agotado':'Presupuesto al '+Math.floor(100*a.used/a.cap)+' %'
 const who=spendSubject(a.project,a.scope,a.subject)
 return {label,who: (a.scope==='project'?'':spendProject(a.project).name+' · ')+who,
  amount:a.level==='unknown'?'Límite de '+fmt(a.cap):fmt(a.used)+' de '+fmt(a.cap)}
}
let spendUnread=0,spendLast=0,spendTimer,spendSerial=0
function spendBadge(){
 return `<b class="counter" id="spendBadge" ${spendUnread?'':'hidden'}>${spendUnread}</b>`
}
function showSpendAlerts(alerts){
 spendUnread=alerts.length
 const badge=$('#spendBadge')
 if(badge){badge.textContent=spendUnread;badge.hidden=!spendUnread}
 const first=alerts[0]
 if(!first){$('#spendToast')?.remove();return}
 if(first.id<=spendLast||modal.open)return
 spendLast=first.id
 const a=spendAlert(first)
 $('#spendToast')?.remove()
 const box=document.createElement('div')
 box.id='spendToast';box.setAttribute('role','status')
 box.innerHTML=`<div class="grow"><b>${esc(a.label)}</b><span>${esc(a.who)}</span><small>${a.amount}</small>
 <button type="button" class="inline">Ver avisos (${spendUnread})</button></div>${ib('close','Ocultar aviso','this.parentElement.remove()')}`
 box.querySelector('.inline').onclick=()=>consumption('alerts')
 document.body.append(box)
 setTimeout(()=>box.remove(),15000)
}
async function pollSpend(){
 if(!linked||!id)return
 const serial=++spendSerial
 try{
  const alerts=await request('/spend/alerts?projects='+spendProjects().join(','))
  if(serial===spendSerial)showSpendAlerts(alerts)
 }catch{} // El próximo sondeo volverá a intentarlo después de un reinicio.
}
function refreshSpend(){
 clearTimeout(spendTimer)
 spendTimer=setTimeout(()=>{
  pollSpend()
  if(modal.open&&$('#spendHub')&&!$('#spendEdit'))loadSpend(true)
 },150)
}
setInterval(pollSpend,8000)
modal.addEventListener('close',()=>{if(spendUnread)pollSpend()})

const spTabs={agents:'Agentes',tasks:'Tareas',projects:'Proyectos',limits:'Presupuestos',alerts:'Avisos',rates:'Tarifas'}
const spKinds={run:'Encargo',quick:'Consulta directa',meeting:'Reunión',flow:'Flujo'}
const spScope={agent:'Agente',project:'Proyecto',task:'Tarea'}
const spendSum=rows=>Object.fromEntries(['input','output','total','cached','written','reasoning','amount','calls','unpriced','unknown','reported','estimated']
 .map(k=>[k,rows.reduce((n,r)=>n+(r[k]||0),0)]))
const spendPrice=v=>v.unpriced===v.calls&&v.calls?'Sin valorar':spendMoney(v.amount)+(v.unpriced?' *':'')
async function showTaskSpend(run){
 const el=$('#taskCost'),project=id
 if(!el)return
 try{
  await syncSpendHistory(project,p)
  const u=await request('/spend',{action:'task',project,task:run.key})
  if(u.calls&&el.isConnected){
   el.textContent=spendPrice(u)+(u.unpriced?' · parcial':u.estimated?' · estimado':'')+' · '
   el.title=spendSource(u)
  }
 }catch{} // El enlace al registro sigue disponible si aún no terminó de guardarse.
}
const spendTokens=v=>v.unknown===v.calls&&v.calls?'Sin datos':count(v.total)+(v.unknown?' *':'')
const spendSource=v=>[v.reported&&count(v.reported)+' con importe comunicado',v.estimated&&count(v.estimated)+' por tarifa',v.unpriced&&count(v.unpriced)+' sin valorar'].filter(Boolean).join(' · ')
const spButton=(action,title,cls='',attrs='')=>`<button type="button" class="${cls}" data-sp="${action}" ${attrs}>${title}</button>`
const spEmpty=text=>`<p class="spEmpty">${text}</p>`
let spendView,spendLoad=0
function consumption(tab='agents',subject=''){
 if(!linked)return legacyConsumption()
 $('#spendToast')?.remove()
 spendView={project:id,period:'all',tab,subject:String(subject)}
 sheet('Consumo y presupuestos','<div id="spendHub" aria-live="polite">Consultando el registro local…</div>')
 $('#spendHub').onclick=spendClick
 loadSpend()
}
async function loadSpend(quiet=false){
 const el=$('#spendHub'),serial=++spendLoad
 const {project,period}=spendView
 try{
  for(const c of catalog)if(!spendImports.has(c.key))await syncSpendHistory(c.key,stored(c))
  await Promise.all(spendImports.values())
  const data=await request('/spend',{action:'summary',project,projects:spendProjects(),period})
  if(serial!==spendLoad||!el.isConnected||!modal.open)return
  spendView.data=data
  showSpendAlerts(data.alerts.filter(a=>!a.seen))
  if(spendView.tab==='alerts')spendLast=Math.max(spendLast,data.alerts[0]?.id||0)
  renderSpend(quiet)
 }catch(e){
  if(serial===spendLoad&&el.isConnected)el.innerHTML=spEmpty(esc(e.message))+spButton('retry','Volver a intentar')
 }
}
function spLimit(scope,subject='',project=spendView.project){
 return spendView.data.limits.find(x=>x.project===project&&x.scope===scope&&x.subject===String(subject))
}
function spBudgetButton(scope,subject='',project=spendView.project){
 return spButton('limit',spLimit(scope,subject,project)?'Editar presupuesto':'Fijar presupuesto','spAction',
  `data-scope="${scope}" data-subject="${esc(subject)}" data-project="${esc(project)}"`)
}
function spBar(limit){
 if(!limit)return ''
 const u=limit.usage
 const line=(metric,used,partial,fmt)=>{
  const cap=limit[metric]
  if(!cap)return ''
  const pct=Math.floor(used*100/cap)
  const balance=partial?'Datos parciales':(used>cap?'Exceso de ':'Quedan ')+fmt(Math.abs(cap-used))
  const amount=partial&&partial===u.calls?'Sin datos':fmt(used)
  return `<div class="spMeter ${pct>=100?'full':pct>=limit.warn?'near':''}"><div><span>${amount} de ${fmt(cap)} · ${balance}</span><b>${partial&&partial===u.calls?'—':pct+' %'}</b></div>
   <div class="spTrack"><i style="width:${Math.min(100,used*100/cap)}%"></i></div></div>`
 }
 return `<div class="spBars"><small>${limit.period==='month'?'Este mes':'Acumulado'} · Aviso al ${limit.warn} % · ${limit.pause?'Pausa activa':'Solo avisos'}</small>
 ${line('tokens',u.total,u.unknown,n=>count(n)+' tokens')}${line('amount',u.amount,u.unpriced,spendMoney)}</div>`
}
function spMetrics(v){
 return `<div class="spMetrics">
 <div><small>Coste · USD</small><strong>${spendPrice(v)}</strong><small>${spendSource(v)||'Sin actividad'}</small></div>
 <div><small>Tokens</small><strong>${spendTokens(v)}</strong><small>${count(v.input)} entrada · ${count(v.output)} salida${v.reasoning?' · '+count(v.reasoning)+' razonamiento':''}</small></div>
 <div><small>Consultas</small><strong>${count(v.calls)}</strong><small>${count(v.cached)} leídos de caché · ${count(v.written)} escritos</small></div>
 </div>${v.unpriced||v.unknown?`<div class="spHold">* Datos parciales. ${v.unknown?count(v.unknown)+' sin recuento de tokens. ':''}${v.unpriced?count(v.unpriced)+' sin coste conocido. '+spButton('rates','Revisar tarifas','inline'):''}</div>`:''}`
}
function spRow(title,sub,u,attrs='',art='',limit=null){
 return `<button type="button" class="spRow" ${attrs}>
 <span class="spIdentity">${art}<span><b>${esc(title)}</b><small>${esc(sub)}</small></span></span>
 <span>${spendTokens(u)}<small>${count(u.calls)} ${u.calls===1?'consulta':'consultas'}</small></span>
 <span>${spendPrice(u)}<small>${u.unpriced?'Parcial':u.estimated?u.reported?'Mixto':'Estimado':u.reported?'Comunicado':'—'}</small></span>
 ${icon('right',16)}${spBar(limit)}</button>`
}
function spTable(label,body){
 return body?`<div class="spTable"><div class="spHead"><span>${label}</span><span>Tokens</span><span>Coste</span></div>${body}</div>`:spEmpty('Aún no hay consultas en este periodo.')
}
function spRows(q,data,tab,subject){
 const {entries,tasks,totals}=data
 if(tab==='projects')return spTable('Proyecto',catalog.map(c=>{
  const u=totals.find(x=>x.project===c.key)||spendSum([])
  return spRow(c.name,c.key===spendView.project?'Proyecto seleccionado':'Ver proyecto',u,
   `data-sp="project" data-project="${esc(c.key)}"`,icon('layers'),spLimit('project','',c.key))
 }).join(''))
 if(tab==='agents')return spTable('Agente',q.people.map((a,i)=>({a,i,u:spendSum(entries.filter(x=>x.agent===i))}))
  .filter(({i,a,u})=>i&&(!a.retired||u.calls||spLimit('agent',i))).sort((a,b)=>b.u.amount-a.u.amount||b.u.total-a.u.total)
  .map(({a,i,u})=>spRow(a.name,a.role+(a.retired?' · '+a.status:''),u,`data-sp="agent" data-subject="${i}"`,
   q===p?avatar(a):icon('team'),spLimit('agent',i))).join(''))
 if(tab==='tasks')return spTable('Tarea',tasks.map(t=>{
  const u=spendSum(entries.filter(x=>x.task===t.task)),run=q.runs.find(r=>r.key===t.task)
  return spRow(spendTitle(q,t.task),[run?.workflow?'Flujo':spKinds[t.kind],spendDate(t.created),run&&stateOf(run)].filter(Boolean).join(' · '),u,
   `data-sp="task" data-subject="${esc(t.task)}"`,icon(run?.workflow?'flow':'tasks'),spLimit('task',t.task))
 }).join(''))
 const detail=entries.filter(x=>tab==='task'?x.task===subject:x.agent===+subject)
 return spTable(tab==='task'?'Agente y modelo':'Tarea y modelo',detail.map(x=>{
  const r=q.runs.find(r=>r.key===x.task),step=r?.workflow?.steps.find(s=>s.id===x.step)
  const title=tab==='task'?q.people[x.agent]?.name||'Agente '+x.agent:spendTitle(q,x.task)
  const info=[step?.title,brands[x.provider],x.model||'Predeterminado',count(x.input)+' entrada',count(x.output)+' salida',x.reasoning&&count(x.reasoning)+' razonamiento',x.cached&&count(x.cached)+' de caché',x.written&&count(x.written)+' a caché'].filter(Boolean).join(' · ')
  return spRow(title,info,x,tab==='task'?`data-sp="agent" data-subject="${x.agent}"`:`data-sp="task" data-subject="${esc(x.task)}"`)
 }).join(''))
}

function spLimits(data,project){
 const list=data.limits.filter(l=>l.project===project&&l.scope!=='project')
 return `<div class="spHeading"><h3>Presupuestos del proyecto</h3>${spBudgetButton('project')}</div>
 ${spBar(spLimit('project'))||spEmpty('El proyecto no tiene límite de gasto.')}
 <div class="spHeading"><h3>Agentes y tareas</h3></div>
 <p>Selecciona un agente o una tarea para definir su presupuesto. Puedes combinar ambos límites con el del proyecto.</p>
 ${list.map(l=>`<div class="spPolicy"><div class="spHeading"><b>${spScope[l.scope]} · ${esc(spendSubject(project,l.scope,l.subject))}</b>
 ${spBudgetButton(l.scope,l.subject)}</div>${spBar(l)}</div>`).join('')}
 <div class="spHeading">${spButton('agents','Ver agentes','spAction')}${spButton('tasks','Ver tareas','spAction')}</div>`
}
function spAlerts(alerts){
 return `<div class="spHeading"><h3>Avisos de todos los proyectos</h3>${spendUnread?spButton('read','Marcar como leídos','spAction'):''}</div>
 ${alerts.map(a=>{
  const msg=spendAlert(a)
  return `<div class="spPolicy"><div class="spHeading"><b>${!a.seen?'<i class="spDot"></i>':''}${esc(msg.who)}</b><small>${spendDate(a.at)}</small></div>
  <div class="spHeading"><span>${msg.label} · ${msg.amount}</span>${spButton('alert','Ver consumo','inline',`data-index="${a.id}"`)}</div></div>`
 }).join('')||spEmpty('Aquí verás los avisos cuando te acerques al límite o falten datos.')}`
}
function spRates({rates,custom,missing}){
 const row=(provider,model,values,type)=>spButton('rate',`<span class="grow">${brands[provider]} · ${esc(model||'Sin modelo identificado')}
 <small>${values?values.map(x=>count(x)).join(' / '):'Asignar tarifa'}</small></span><small>${type}</small>${icon('right',16)}`,'item',`data-provider="${provider}" data-model="${esc(model)}"`)
 return `<div class="spHeading"><h3>Tarifas por millón de tokens</h3>${spButton('rate','Añadir tarifa','spAction')}</div>
 <p>USD por entrada, salida, lectura y escritura de caché, en ese orden. Sala usa primero el coste comunicado por el proveedor, después tu tarifa de proyecto y por último la tarifa de referencia.</p>
 ${missing.length?'<h3>Sin tarifa</h3>'+missing.map(([p,m])=>row(p,m,null,'Pendiente')).join(''):''}
 ${custom.length?'<h3>Personalizadas</h3>'+custom.map(x=>row(x.provider,x.model,x.rates,'Proyecto')).join(''):''}
 <h3>Referencias de API</h3><small>Precios base de texto. Algunos modelos aplican recargos por contexto largo.</small>
 ${Object.entries(rates).flatMap(([p,list])=>Object.entries(list).map(([m,v])=>row(p,m,v,'Base'))).join('')}`
}
function renderSpend(quiet=false){
 const el=$('#spendHub'),{tab,subject,period,project,data}=spendView
 if(!el||!data)return
 const q=stored(spendProject(project)),detail=tab==='task'||tab==='agent'
 const overall=tab==='projects',stats=['agents','tasks','projects','task','agent'].includes(tab)
 const scope=detail?tab:'project',title=spendSubject(project,scope,subject)
 const run=tab==='task'&&q.runs.find(r=>r.key===subject)
 const u=overall?spendSum(data.totals):detail?spendSum(data.entries.filter(x=>tab==='task'?x.task===subject:x.agent===+subject)):
  data.totals.find(t=>t.project===project)||spendSum([])
 const head=`<div class="spToolbar">
 ${overall||tab==='alerts'?'<b>Todos los proyectos</b>':`<select aria-label="Proyecto de consumo" id="spProject">${catalog.map(c=>`<option value="${esc(c.key)}" ${project===c.key?'selected':''}>${esc(c.name)}</option>`).join('')}</select>`}
 ${stats?`<select aria-label="Periodo de consumo" id="spPeriod"><option value="all">Todo el historial</option><option value="month" ${period==='month'?'selected':''}>Este mes</option></select>`:''}
 </div><div class="spTabs">${Object.entries(spTabs).map(([key,label])=>spButton(key,label+(key==='alerts'&&spendUnread?' ('+spendUnread+')':''),'',
 `aria-pressed="${key===(detail?tab+'s':tab)}"`)).join('')}</div>`
 let body
 if(stats){
  const tracking=run&&project===id?spButton('tracking','Ver seguimiento','inline'):''
  body=`<div class="spHeading"><h3>${detail?spScope[scope]+' · '+esc(title):overall?'Consumo total':'Consumo del proyecto'}</h3>
  ${tracking}${overall?'':spBudgetButton(scope,subject)}</div>
  ${spMetrics(u)}${overall?'':spBar(spLimit(scope,subject))}
  ${spRows(q,data,tab,subject)}`
 }else if(tab==='rates')body=spRates(data)
 else if(tab==='limits')body=spLimits(data,project)
 else body=spAlerts(data.alerts)
 const scroll=modal.scrollTop
 el.innerHTML=head+body+'<small class="spNote">Solo se incluye la actividad registrada por Sala. Los importes de API pueden diferir de tu factura o suscripción.</small>'
 if($('#spProject'))$('#spProject').onchange=e=>spendGo(detail?tab+'s':tab,'',e.target.value)
 if($('#spPeriod'))$('#spPeriod').onchange=e=>{spendView.period=e.target.value;loadSpend()}
 modal.scrollTop=quiet?scroll:0
}
function spendGo(tab,subject='',project=spendView.project){
 const changed=spendView.project!==project
 Object.assign(spendView,{tab,subject,project})
 if(tab==='alerts')spendLast=Math.max(spendLast,spendView.data.alerts[0]?.id||0)
 if(changed)loadSpend()
 else renderSpend()
}
function editSpend(d){
 ++spendLoad
 const {project,data}=spendView
 const budget=d.sp==='limit',scope=d.scope,subject=d.subject
 const old=budget?spLimit(scope,subject):data.custom.find(x=>x.provider===d.provider&&x.model===d.model)
 const rates=old?.rates||data.rates[d.provider]?.[d.model]
 const editor=budget?`<h3>Presupuesto · ${esc(spendSubject(project,scope,subject))}</h3>
 <p>${scope==='task'?'Toda la ejecución, incluidas las delegaciones y revisiones.':scope==='agent'?'Todas las consultas de este agente en el proyecto.':'Todas las consultas de este proyecto.'} Se incluye el consumo ya registrado.</p>
 ${spendConfig(old,scope==='task')}`:
 `<h3>Tarifa de proyecto</h3><div class="spFields">${field('Proveedor','spProvider',d.provider||'codex',providerOptions)}
 ${field('Modelo','spModel',d.model||'',null,false,true)}</div>
 <small>Deja el modelo vacío para las consultas de este proveedor que no identifiquen su modelo.</small>
 <h3>USD por millón de tokens</h3><div class="spFields">${['Entrada','Salida y razonamiento','Lectura de caché','Escritura de caché'].map((label,i)=>
 `<label>${label}<input required name="spRate${i}" type="number" min="0" step="0.000001" max="1000000" value="${rates?.[i]??''}"></label>`).join('')}</div>
 <p>La tarifa se aplicará a las consultas futuras y a las pendientes con datos suficientes. Los costes ya calculados se conservan.</p>`
 $('#spendHub').innerHTML=`<div id="spendEdit">${spButton('back','← '+esc(spendProject(project).name),'inline')}
 ${editor}<p role="alert" id="spError"></p><div class="row">${old?spButton('remove',budget?'Quitar presupuesto':'Quitar tarifa','spRemove'):''}
 <span class="grow"></span>${spButton('back','Cancelar')}${spButton('save',budget?'Guardar presupuesto':'Guardar tarifa','primary')}</div></div>`
 if(!budget&&d.provider)form.elements.spProvider.disabled=form.elements.spModel.disabled=true
 spendView.edit={budget,scope,subject}
 modal.scrollTop=0
}
async function spendClick(e){
 const button=e.target.closest('button[data-sp]')
 if(!button||button.disabled)return
 const d=button.dataset,action=d.sp,{data,project,subject,edit}=spendView
 if(action==='retry'||action==='back')return loadSpend()
 if(action==='tracking')return runDetail(p.runs.findIndex(r=>r.key===subject))
 if(action==='project')return spendGo('agents','',d.project)
 if(action==='alert'){
  const a=data.alerts.find(x=>x.id===+d.index)
  Object.assign(spendView,{period:a.cycle?'month':'all',project:a.project,tab:a.scope==='project'?'agents':a.scope,subject:a.subject})
  return loadSpend()
 }
 if(action==='limit'||action==='rate')return editSpend(d)
 if(action in spTabs||action==='task'||action==='agent')return spendGo(action,d.subject)
 const remove=action==='remove'
 const hub=$('#spendHub')
 try{
  let payload
  if(action==='read')payload={action,projects:spendProjects(),through:data.alerts[0].id}
  else if(action==='save'||remove){
   if(!remove&&!form.reportValidity())return
   if(remove&&!confirm(edit.budget?'¿Quitar este presupuesto? Se conservará el consumo.':'¿Quitar esta tarifa personalizada?'))return
   if(edit.budget){
    const limit=remove?{}:spendValues()
    if(!remove&&!limit.tokens&&!limit.usd)throw Error('Indica un límite de tokens o de coste.')
    payload={action:'limit',scope:edit.scope,subject:edit.subject,limit}
   }else{
    const f=form.elements
    payload={action:'rate',provider:f.spProvider.value,model:f.spModel.value.trim(),rates:Array.from({length:4},(_,i)=>f['spRate'+i].value),remove}
   }
  }else return
  button.disabled=true
  await request('/spend',{project,...payload})
  if(hub.isConnected)await loadSpend()
  pollSpend()
 }catch(err){
  if(hub.isConnected){
   button.disabled=false
   if($('#spError'))$('#spError').textContent=err.message
   else alert(err.message)
  }
 }
}
