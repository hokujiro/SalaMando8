// Las posiciones de people son también los identificadores de los historiales.
// No compactar el array al quitar un perfil.
const chart=document.createElement('dialog')
chart.id='chart'
chart.setAttribute('aria-labelledby','chartTitle')
document.body.append(chart)
Object.assign(shapes,{
 archive:'M3 4h18v5H3z M5 9v11h14V9 M10 13h4',
 trash:'M3 6h18 M9 6V3h6v3 M6 6l1 15h10l1-15 M10 10v7m4-7v7',
 fit:'M4 10V4h6m4 0h6v6m0 4v6h-6m-4 0H4v-6',
 minus:'M5 12h14',undo:'M8 5L3 10l5 5 M3 10h11q7 0 7 6t-7 5',
 download:'M12 3v12m-5-5 5 5 5-5M4 16v5h16v-5',
 lock:'M6 10h12v10H6z M8 10V7a4 4 0 0 1 8 0v3'
})
let chartFocus=null, chartTab='team', chartZoom=null, chartVersion, chartNotice='', chartUndo=null
const archived=()=>p.people.flatMap((a,i)=>a.retired==='archive'?[i]:[])
const fixed=i=>i===0||i===primary(p)
const canMove=i=>present(i)&&!fixed(i)&&i!==p.lead
const reportsTo=i=>members().filter(([j])=>parentOf(j)===i).map(([j])=>j)
const busyAgent=i=>running?.i===i||active(i)
const getCard=i=>chart.querySelector('[data-person="'+i+'"]')

// También valida una reasignación conjunta antes de cambiar el registro.
function canReport(i,boss,changes=new Map()){
 if(!present(boss))return false
 const seen=new Set([i])
 for(let j=boss;j!==null;j=changes.has(j)?changes.get(j):parentOf(j)){
  if(!present(j)||seen.has(j))return false
  seen.add(j)
 }
 return true
}
function structure(){
 chartTab='team';chartZoom=null;chartNotice='';chartFocus=null;chartUndo=null
 chart.showModal()
 paintChart()
}
function chartMessage(text,problem=false){
 const hint=$('#chartHint')
 if(!hint)return
 hint.textContent=text
 hint.classList.toggle('problem',problem)
}
function chartChanged(message,focus){
 chartFocus=focus
 chartNotice=message
 save()
 view()
 paintChart()
}
modal.addEventListener('close',()=>{
 if(chart.open&&!modal.open&&chartVersion!==version)paintChart()
})
function chartCard({i,label}){
 const a=p.people[i], cfg=i?settings(i):null, locked=!canMove(i)
 const title=locked?(i===p.lead?'Para mover la jefatura, cambia antes el titular en Editar proyecto y jefatura.':'Puesto fijo'):'Arrastrar para cambiar de responsable'
 const warning=label.includes('ciclo')||label.includes('no encontrado')||i!==0&&parentOf(i)===null
 const role=cfg?.role||a.role
 const badge=i===p.lead?'Jefatura':i===primary(p)?'Global':i===0?'Tú':''
 return `<div class="member ${locked?'fixed':''} ${badge?'keyRole':''} ${warning?'warning':''}" data-person="${i}" draggable="${!locked}" title="${esc(a.name+' · '+role+' · '+label)}">
  <div class="nodeInfo">
   <button type="button" class="nodeChat" onclick="chat(${i})" title="Abrir chat de ${nameOf(i)}">${avatar(a)}<span><strong>${nameOf(i)}</strong><small>${esc(role)}</small></span></button>
   <button class="nodeMenu" aria-label="Opciones de ${nameOf(i)}" title="Opciones" onclick="nodeActions(${i})">•••</button>
  </div>
  <div class="nodeFoot">
   <span class="grip" title="${title}">${locked?icon('lock',13):'<span></span>'}</span>
   ${i?'<span class="engine '+cfg.engine+'">'+brands[cfg.engine]+'</span>':'<span>Dirección</span>'}
   ${badge?'<span class="nodeBadge">'+badge+'</span>':''}
   ${ib('plus','Añadir subordinado de '+a.name,'person(undefined,'+i+')','nodeAdd')}
  </div>
  <small class="${warning?'nodeWarning':'sr'}">${esc(label)}</small>
  ${a.status!=='Activo'?'<small class="nodeWarning">'+esc(a.status)+'</small>':''}
 </div>`
}
function treeHTML(){
 // La visita en profundidad corta ciclos de datos antiguos. Las ramas sueltas
 // siguen siendo editables, aun cuando falte su responsable.
 const roots=[], stack=[]
 for(const row of relations()){
  const node={row,children:[]}
  if(row.level)stack[row.level-1].children.push(node)
  else roots.push(node)
  stack[row.level]=node
 }
 const branch=({row,children})=>'<li>'+chartCard(row)+(children.length?'<ul>'+children.map(branch).join('')+'</ul>':'')+'</li>'
 return '<ul class="forest">'+roots.map(branch).join('')+'</ul>'
}
function archiveHTML(){
 const rows=archived().map(i=>`<div class="archiveRow">
  <button class="nodeChat" onclick="chat(${i})" title="Abrir historial">${avatar(p.people[i])}<span><strong>${nameOf(i)}</strong><small>${esc(p.people[i].role)}</small></span></button>
  <button class="roster" onclick="restoreAgent(${i})">Restaurar</button>
  ${ib('trash','Eliminar definitivamente a '+p.people[i].name,'retireAgent('+i+',true)','danger')}
 </div>`)
 return '<div class="archiveList">'+(rows.join('')||'<div class="emptyArchive">'+icon('archive',32)+'<h3>No hay agentes archivados</h3><p>Al archivar un agente podrás restaurar su perfil y consultar su historial aquí.</p></div>')+'</div>'
}
function paintChart(){
 const showTree=chartTab==='team', old=$('#chartScroll')
 const pos=old&&!old.hidden&&old.dataset.tab===chartTab?[old.scrollLeft,old.scrollTop]:null
 const focus=chartFocus
 chartFocus=null
 chartVersion=version
 chart.innerHTML=`<div class="chartHead">
   <div class="chartMark">${icon('org',23)}</div>
   <div class="grow"><h2 id="chartTitle">Organigrama</h2><small>${esc(projectName())} · ${members().length} participantes</small></div>
   <button id="saveTeamTemplate" class="roster" onclick="saveTeamTemplate()" aria-label="Guardar como plantilla" title="Guardar como plantilla">${icon('save',16)}<span>Guardar como plantilla</span></button>
   <button class="primary" id="chartNew" onclick="person()">${icon('plus',17)}Añadir agente</button>
   ${ib('close','Cerrar','chart.close()')}
  </div>
  <div class="chartToolbar">
   <button class="chartTab ${showTree?'chosen':''}" aria-pressed="${showTree}" onclick="switchChart('team')">${icon('team',16)}Equipo</button>
   <button class="chartTab ${showTree?'':'chosen'}" aria-pressed="${!showTree}" onclick="switchChart('archive')">${icon('archive',16)}Archivados (${archived().length})</button>
   <button class="chartTemplates" onclick="templateGallery()">${icon('layers',16)}Plantillas</button>
   <button class="chartProject" onclick="projectDetails()" aria-label="Editar proyecto y jefatura" title="Editar proyecto y jefatura">${icon('pen',15)}<span>Editar proyecto y jefatura</span></button>
  </div>
  ${p.idea&&showTree?'<div class="chartIdea">'+esc(p.idea)+'</div>':''}
  <div id="chartScroll" data-tab="${chartTab}">
   ${showTree?'<div class="chartCanvas"><div id="org">'+treeHTML()+'</div></div>':archiveHTML()}
  </div>
  <div class="chartBottom">
   <div class="chartHelp"><span role="status" id="chartHint"></span>${chartUndo&&showTree?'<button onclick="undoMove()">Deshacer</button>':''}</div>
   ${showTree?'<div class="zoomTools">'+ib('minus','Alejar','zoomChart(-.1)')+'<output id="zoomLevel"></output>'+ib('plus','Acercar','zoomChart(.1)')+ib('fit','Ajustar a pantalla','fitChart()')+'</div>':''}
   <button id="chartExport" onclick="exportTeam()" title="Exportar equipo en Markdown">${icon('download',16)}<span>Exportar equipo en Markdown</span></button>
  </div>`
 chartMessage(chartNotice||(showTree?(matchMedia('(pointer:coarse)').matches?'Arrastra desde los seis puntos o pulsa ••• para cambiar el responsable.':'Arrastra una ficha sobre su nuevo responsable o usa ••• para ver las opciones.'):'Los agentes archivados conservan su perfil y sus conversaciones.'))
 chartNotice=''
 if(!showTree)return
 if(chartZoom===null)fitChart()
 else applyZoom()
 const scroll=$('#chartScroll')
 if(pos){scroll.scrollLeft=pos[0];scroll.scrollTop=pos[1]}
 if(focus!=null){
  const node=getCard(focus)
  node?.classList.add('recent')
  node?.scrollIntoView({block:'nearest',inline:'nearest'})
 }
}
function switchChart(tab){
 chartTab=tab
 paintChart()
}
function applyZoom(){
 $('#org').style.zoom=chartZoom
 $('#zoomLevel').textContent=Math.round(chartZoom*100)+'%'
}
function fitChart(){
 const scroll=$('#chartScroll'),org=$('#org')
 org.style.zoom=1
 const fit=Math.min((scroll.clientWidth-48)/org.offsetWidth,(scroll.clientHeight-48)/org.offsetHeight,1)
 chartZoom=Math.max(scroll.clientWidth<600?.9:.72,fit)
 applyZoom()
 scroll.scrollLeft=(scroll.scrollWidth-scroll.clientWidth)/2
 scroll.scrollTop=0
}
function zoomChart(by){
 const scroll=$('#chartScroll'),x=(scroll.scrollLeft+scroll.clientWidth/2)/scroll.scrollWidth
 const y=(scroll.scrollTop+scroll.clientHeight/2)/scroll.scrollHeight
 chartZoom=Math.max(.35,Math.min(1.6,chartZoom+by))
 applyZoom()
 scroll.scrollLeft=x*scroll.scrollWidth-scroll.clientWidth/2
 scroll.scrollTop=y*scroll.scrollHeight-scroll.clientHeight/2
}
function nodeActions(i){
 const a=p.people[i]
 const action=(iconKey,name,fn,cls='')=>'<button type="button" class="item '+cls+'" onclick="'+fn+'">'+icon(iconKey)+name+'</button>'
 const protectedRole=fixed(i)
 sheet(a.name,`<div class="nodeActions">
  <small>${esc(a.role)}${parentOf(i)!==null?' · Reporta a '+nameOf(parentOf(i)):''}</small>
  ${action('chat','Abrir chat','chat('+i+')')}
  ${action('plus','Añadir subordinado','person(undefined,'+i+')')}
  ${action('pen','Editar perfil','person('+i+')')}
  ${canMove(i)?action('org','Cambiar responsable','chooseBoss('+i+')'):''}
  ${i===p.lead?action('org','Cambiar jefatura de proyecto','projectDetails()'):''}
  ${protectedRole?'<small>Este puesto es fijo en la dirección del equipo.</small>':
   action('archive','Archivar agente','retireAgent('+i+',false)')+action('trash','Eliminar agente','retireAgent('+i+',true)','danger')}
 </div>`)
}
function moveAgent(i,boss){
 if(!canMove(i)||!canReport(i,boss)){
  chartMessage('Movimiento no válido. Un agente no puede depender de sí mismo ni de su propia rama.',true)
  return false
 }
 const old=parentOf(i)
 if(old===boss){chartMessage('Ese agente ya reporta a '+p.people[boss].name+'.');return true}
 chartUndo={i,old,boss}
 p.people[i].boss=String(boss)
 chartChanged(p.people[i].name+' ahora reporta a '+p.people[boss].name+'.',i)
 return true
}
function undoMove(){
 const {i,old,boss}=chartUndo
 chartUndo=null
 if(!canMove(i)||parentOf(i)!==boss||(old!==null&&!canReport(i,old))){
  chartMessage('El equipo cambió. Vuelve a elegir un responsable.',true)
  return
 }
 p.people[i].boss=old===null?'':String(old)
 chartChanged('Movimiento deshecho.',i)
}
function chooseBoss(i){
 const options=members().filter(([j])=>canReport(i,j))
 edit('Cambiar responsable de '+p.people[i].name,field('Reporta a','boss',parentOf(i),options)+
 '<p>Se moverá toda su rama. Las tareas en curso mantienen el equipo con el que empezaron.</p>',d=>moveAgent(i,+d.boss))
}
function restoreAgent(i){
 const a=p.people[i]
 if(a.retired!=='archive')return
 const options=members().filter(([j])=>canReport(i,j))
 const previous=options.some(([j])=>j===a.formerBoss)?a.formerBoss:p.lead??primary(p)
 edit('Restaurar a '+a.name,field('Reporta a','boss',previous,options)+
 '<p>Se recuperan el perfil, las skills y el estado anterior. Los antiguos subordinados conservarán sus responsables actuales.</p>',d=>{
  if(!canReport(i,+d.boss))return false
  a.boss=d.boss
  a.status=a.formerStatus||'Activo'
  delete a.formerBoss;delete a.formerStatus;delete a.retired
  chartTab='team'
  chartChanged(a.name+' vuelve al equipo.',i)
 })
 $('form .primary').textContent='Restaurar'
}
function retireAgent(i,erase){
 const a=p.people[i]
 if(fixed(i)||a.retired==='delete'||(a.retired&&!erase))return
 if(busyAgent(i))return sheet('Agente en uso','<p>Espera a que termine el encargo de '+nameOf(i)+' o detenlo en Tareas antes de retirar este perfil.</p>')
 const children=reportsTo(i),lead=i===p.lead
 const candidates=members().filter(([j])=>j!==i)
 const normal=candidates.filter(([j])=>canReport(i,j))
 const previous=parentOf(i), fallback=normal.some(([j])=>j===previous)?previous:primary(p)
 const pendingJobs=p.jobs.filter(j=>+j.owner===i&&j.state!=='Hecho')
 const operation=erase?'Eliminar':'Archivar'
 const effect=erase?'Se borran definitivamente el perfil, las skills propias y el borrador. Esta acción no se puede deshacer.':'El agente dejará de recibir tareas. Podrás restaurar su perfil y sus skills desde Archivados.'
 const leadField=lead?field('Nueva jefatura de proyecto','successor','',[['','Dejar la jefatura vacante'],...candidates.filter(([j])=>!fixed(j))],false,true)+
   '<small>La nueva jefatura reportará a Tommy Tomato.</small>':''
 const bulk=children.length>1?field('Asignar todos a','bulk',fallback,normal):''
 const rows=children.map(j=>{
  const options=candidates.filter(([k])=>canReport(j,k))
  return '<div class="handoverRow">'+avatar(p.people[j])+field('Responsable de '+nameOf(j),'manager'+j,fallback,options)+'</div>'
 }).join('')
 const handover=children.length?'<div class="handover"><h3>Subordinados directos ('+children.length+')</h3>'+bulk+rows+'</div>':''
 const tasks=pendingJobs.length?field('Responsable de encargos manuales pendientes ('+pendingJobs.length+')','jobsOwner',fallback,candidates):''
 edit(operation+' a '+a.name,'<div class="handoverForm"><p>'+effect+' Se conservan los chats, los informes y el consumo histórico.</p>'+
  leadField+handover+tasks+'<p class="danger" id="moveError" role="alert"></p></div>',d=>{
   const fail=text=>{$('#moveError').textContent=text;return false}
   if(busyAgent(i))return fail('Hay una ejecución pendiente para este agente.')
   const successor=d.successor?+d.successor:null
   const changes=new Map()
   if(successor!==null){
    if(!lead||successor===i||!present(successor)||fixed(successor))return fail('Elige otra jefatura.')
    changes.set(successor,primary(p))
   }
   for(const j of children){
    if(j!==successor)changes.set(j,+d['manager'+j])
   }
   for(const [j,k] of changes){
    if(k===i||!canReport(j,k,changes))return fail('Hay una dependencia circular. Revisa el responsable de '+p.people[j].name+'.')
   }
   if(pendingJobs.length&&(!present(d.jobsOwner)||+d.jobsOwner===i))return fail('Elige un responsable para los encargos pendientes.')
   // Solo se modifican los datos una vez comprobado el conjunto de destinos.
   for(const [j,k] of changes)p.people[j].boss=String(k)
   for(const job of pendingJobs)job.owner=d.jobsOwner
   if(lead)p.lead=successor
   if(erase){
    if(p.profiles)delete p.profiles[a.memberId]
    p.people[i]={memberId:a.memberId,name:a.name,role:'Agente eliminado',retired:'delete',
                 status:'Eliminado',boss:'',draft:'',messages:a.messages}
   }else{
    a.formerBoss=previous;a.formerStatus=a.status;a.retired='archive';a.status='Archivado';a.boss=''
   }
   if(current===i)current=-1
   chartUndo=null
   chartChanged(a.name+(erase?' se ha eliminado.':' se ha archivado.'),successor??fallback)
  })
 const submit=$('form .primary'),els=form.elements
 submit.textContent=erase?'Eliminar definitivamente':'Archivar agente'
 if(erase)submit.classList.add('deleteConfirm')
 const managerOf=j=>els.namedItem('manager'+j)
 function fillManagers(){
  const target=els.bulk.value
  for(const j of children)if(!managerOf(j).disabled)managerOf(j).value=target
  $('#moveError').textContent=''
 }
 if(els.bulk)els.bulk.onchange=fillManagers
 if(els.successor)els.successor.onchange=()=>{
  const successor=els.successor.value
  if(els.bulk){
   els.bulk.replaceChildren(...normal.map(([k,label])=>new Option(label,k)))
   if(successor&&!normal.some(([k])=>k===+successor))els.bulk.add(new Option(p.people[successor].name+' · Nueva jefatura',successor))
   els.bulk.value=successor||String(fallback)
  }
  for(const j of children){
   const el=managerOf(j)
   el.disabled=successor===String(j)
   el.value=el.disabled?String(primary(p)):successor||String(fallback)
  }
  if(els.jobsOwner)els.jobsOwner.value=successor||String(fallback)
  $('#moveError').textContent=''
 }
}

// El ratón utiliza el arrastre nativo. En pantallas táctiles se arrastra desde
// el asa, dejando el resto del lienzo disponible para desplazarse.
let drag=null, scrollFrame=0
function dragBegin(card){
 const i=+card.dataset.person
 if(!canMove(i))return
 drag={i,card,target:null}
 card.classList.add('moving')
 chart.classList.add('dragging')
 for(const node of chart.querySelectorAll('.member')){
  if(!canReport(i,+node.dataset.person))node.classList.add('unavailable')
 }
 chartMessage('Suelta a '+p.people[i].name+' sobre su nuevo responsable.')
}
function dragOver(x,y){
 if(!drag)return
 const target=document.elementFromPoint(x,y)?.closest('#org .member')
 if(target!==drag.target){
  drag.target?.classList.remove('dropTarget')
  drag.target=target
  target?.classList.add('dropTarget')
  if(target){
   const boss=+target.dataset.person
   const ok=canReport(drag.i,boss)
   chartMessage(ok?p.people[drag.i].name+' → '+p.people[boss].name:'No puedes asignar un agente a su propia rama.',!ok)
  }else chartMessage('Suelta la ficha sobre su nuevo responsable.')
 }
 drag.x=x;drag.y=y
 if(!scrollFrame)scrollFrame=requestAnimationFrame(edgeScroll)
}
function edgeScroll(){
 scrollFrame=0
 if(!drag)return
 const scroller=$('#chartScroll'),rect=scroller.getBoundingClientRect()
 const d=(v,min,max)=>v<min+32?-10:v>max-32?10:0
 const dx=d(drag.x,rect.left,rect.right),dy=d(drag.y,rect.top,rect.bottom)
 if(dx||dy){
  scroller.scrollBy(dx,dy)
  dragOver(drag.x,drag.y)
 }
}
function dragFinish(commit){
 if(!drag)return
 const {i,target,ghost}=drag
 cancelAnimationFrame(scrollFrame);scrollFrame=0
 drag=null
 ghost?.remove()
 chart.classList.remove('dragging')
 for(const node of chart.querySelectorAll('.member'))node.classList.remove('moving','unavailable','dropTarget')
 if(commit&&target)moveAgent(i,+target.dataset.person)
 else chartMessage('Sin cambios. Arrastra una ficha sobre su nuevo responsable.')
}
chart.addEventListener('dragstart',e=>{
 const card=e.target.closest('.member')
 if(!card||!canMove(+card.dataset.person)){e.preventDefault();return}
 e.dataTransfer.effectAllowed='move'
 e.dataTransfer.setData('text/plain',card.dataset.person)
 dragBegin(card)
})
chart.addEventListener('dragover',e=>{
 if(!drag)return
 e.preventDefault()
 dragOver(e.clientX,e.clientY)
 e.dataTransfer.dropEffect=drag.target?'move':'none'
})
chart.addEventListener('drop',e=>{
 if(!drag)return
 e.preventDefault()
 dragOver(e.clientX,e.clientY)
 dragFinish(true)
})
chart.addEventListener('dragend',()=>dragFinish(false))
chart.addEventListener('close',()=>{
 dragFinish(false)
 if(!chart.open)chart.replaceChildren()
})
window.addEventListener('resize',()=>{
 if(chart.open&&chartTab==='team'&&!drag)fitChart()
})
chart.addEventListener('pointerdown',e=>{
 const card=e.target.closest('.grip')?.closest('.member')
 if(e.pointerType==='mouse'||!card||drag||!canMove(+card.dataset.person))return
 e.preventDefault()
 chart.setPointerCapture(e.pointerId)
 dragBegin(card)
 drag.pointer=e.pointerId
 drag.ghost=document.createElement('span')
 drag.ghost.className='dragGhost'
 drag.ghost.textContent=p.people[drag.i].name
 chart.append(drag.ghost)
 moveGhost(e)
})
function moveGhost(e){
 if(!drag||drag.pointer!==e.pointerId)return
 const box=chart.getBoundingClientRect()
 drag.ghost.style.left=(e.clientX-box.left)+'px'
 drag.ghost.style.top=(e.clientY-box.top)+'px'
 dragOver(e.clientX,e.clientY)
}
chart.addEventListener('pointermove',moveGhost)
chart.addEventListener('pointerup',e=>{
 if(drag?.pointer===e.pointerId){moveGhost(e);dragFinish(true)}
})
chart.addEventListener('pointercancel',e=>{if(drag?.pointer===e.pointerId)dragFinish(false)})
