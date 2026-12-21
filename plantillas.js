// Los responsables locales se guardan por posición dentro de la plantilla.
// Dirección y coordinación son referencias al destino, nunca perfiles copiados.
const templateStore='teamTemplates'
const teamTemplates=()=>JSON.parse(archiveRead(prefix+templateStore)||'[]')
const skillContent=({name,body})=>({name,body})
const skillCount=t=>t.agents.reduce((n,a)=>n+a.skills.length+Number(!!a.shared),0)
const teamSize=t=>t.agents.length+(t.agents.length===1?' agente':' agentes')
const cleanName=s=>s.trim().normalize('NFC').toLocaleLowerCase('es')
const templatePolicy='Los agentes empiezan activos, sin chats, tareas, instrucciones personales ni memoria. Se mantienen Dirección y Tommy.'

function captureTeam(){
 const ids=members().map(([i])=>i).filter(i=>!fixed(i))
 const slots=new Map(ids.map((i,k)=>[i,k]))
 slots.set(0,'direction')
 slots.set(primary(p),'tommy')
 const sharedSkills=library()
 const agents=ids.map(i=>{
  const a=p.people[i],cfg=settings(i),boss=parentOf(i)
  if((boss===null&&a.boss!=null&&a.boss!=='')||(boss!==null&&!canReport(i,boss)))
   throw Error('Revisa el responsable de '+a.name+' antes de guardar la plantilla.')
  const shared=sharedSkills.find(s=>s.key===cfg.skillId)
  // Lista explícita de campos. No copiar people, profiles ni los datos del proyecto.
  const {photo,...appearance}=castFor(i)
  return {name:a.name,role:a.role,appearance,boss:boss===null?null:slots.get(boss),
          engine:cfg.engine,model:cfg.model||'',skills:cfg.custom.map(skillContent),
          shared:shared?{key:shared.key,...skillContent(shared)}:null}
 })
 return {agents,lead:p.lead==null?null:slots.get(p.lead)}
}

function validateTemplate(t){
 if(!t||!Array.isArray(t.agents)||!t.agents.length)return false
 const validIndex=k=>Number.isInteger(k)&&k>=0&&k<t.agents.length
 const text=(s,n)=>typeof s==='string'&&s.trim().length>0&&s.length<=n
 const validSkill=s=>s&&text(s.name,70)&&text(s.body,4000)
 if(t.lead!==null&&(!validIndex(t.lead)||t.agents[t.lead]?.boss!=='tommy'))return false
 for(const [i,a] of t.agents.entries()){
  if(!a||!text(a.name,90)||!text(a.role,90)||!Object.hasOwn(brands,a.engine)||
     typeof a.model!=='string'||(a.model&&!/^[a-zA-Z0-9][a-zA-Z0-9._:-]{0,89}$/.test(a.model))||
     !Array.isArray(a.skills)||!a.skills.every(validSkill)||
     (a.shared!==null&&(!validSkill(a.shared)||!text(a.shared.key,100))))return false
  const path=new Set([i])
  for(let k=a.boss;![null,'direction','tommy'].includes(k);k=t.agents[k].boss){
   if(!validIndex(k)||path.has(k)||!t.agents[k])return false
   path.add(k)
  }
 }
 return true
}

function currentTemplate(t){
 const stored=t&&teamTemplates().find(row=>row.key===t.key)
 if(!validateTemplate(t)||JSON.stringify(t)!==JSON.stringify(stored)){
  alert('La plantilla ha cambiado o contiene datos inválidos. Vuelve a abrirla.')
  return false
 }
 return true
}

function uniqueName(name,used,max){
 let value=name
 for(let n=2;used.has(cleanName(value));n++){
  const suffix=' ('+n+')'
  value=name.slice(0,max-suffix.length).trimEnd()+suffix
 }
 used.add(cleanName(value))
 return value
}
function teamNames(t,q){
 const staff=members(q)
 if(staff.length===2)return t.agents.map(a=>a.name)
 const names=new Set(staff.map(([i])=>cleanName(q.people[i].name)))
 return t.agents.map(a=>uniqueName(a.name,names,90))
}
function skillProfile(agent,available){
 const skills=agent.skills.map(s=>({key:uid(),...skillContent(s)}))
 let skillId=''
 const s=agent.shared
 if(s){
  if(available.some(x=>x.key===s.key&&x.name===s.name&&x.body===s.body)){
   skillId=s.key
  }else{
   // La plantilla conserva el procedimiento aunque la biblioteca haya cambiado.
   const names=new Set(skills.map(x=>cleanName(x.name)))
   skills.push({key:uid(),name:uniqueName(s.name,names,70),body:s.body})
  }
 }
 return {engine:agent.engine,model:agent.model,style:'',skills,skillId}
}
function installTeam(q,key,t,adoptLead=q.lead==null){
 if(!validateTemplate(t))throw Error('Plantilla no válida')
 const offset=q.people.length,names=teamNames(t,q),available=library()
 const resolve=k=>k===null?'':String(k==='direction'?0:k==='tommy'?primary(q):offset+k)
 const profiles={}
 const additions=t.agents.map((a,i)=>{
  const memberId=key+':'+(offset+i)
  profiles[memberId]=skillProfile(a,available)
  const {photo,...appearance}=normalizeCast(a.appearance,offset+i)
  return {memberId,name:names[i],appearance,role:a.role,boss:resolve(a.boss),status:'Activo',messages:[],draft:''}
 })
 q.people.push(...additions)
 Object.assign(q.profiles??={},profiles)
 if(adoptLead&&t.lead!==null)q.lead=offset+t.lead
 return offset
}

// Vista previa común para guardar, crear un proyecto y añadir a uno que ya existe.
function templatePreview(t,names=t.agents.map(a=>a.name),direction=p.people[0].name){
 const level=i=>{
  let depth=0
  for(let j=t.agents[i].boss;Number.isInteger(j);j=t.agents[j].boss)depth++
  return depth
 }
 const manager=k=>k===null?'Sin responsable':k==='direction'?direction:k==='tommy'?TOMMY.name:names[k]
 const order=t.agents.map((_,i)=>i).sort((a,b)=>level(a)-level(b)||Number(b===t.lead)-Number(a===t.lead))
 const rows=order.map(i=>{
  const a=t.agents[i]
  const skills=a.shared?[...a.skills,a.shared]:a.skills
  return `<div class="templateAgent">
   <div class="templateRole"><b>${esc(names[i])}</b>${i===t.lead?'<span class="tag">Jefatura</span>':''}<span>${esc(a.role)}</span></div>
   <small>${icon('org',14)} ${a.boss===null?'':'Reporta a '}${esc(manager(a.boss))}</small>
   <div class="templateEngine"><span class="engine ${a.engine}">${brands[a.engine]}</span> · ${esc(a.model||'Modelo predeterminado')}</div>
   ${skills.map(s=>'<details><summary>'+esc(s.name)+'</summary><pre>'+esc(s.body)+'</pre></details>').join('')}
  </div>`
 }).join('')
 const n=skillCount(t)
 return `<div class="templatePreview">
  <div class="templateCount">${icon('team',16)}${teamSize(t)} · ${n} ${n===1?'skill':'skills'}</div>
  <div class="templateRows" tabindex="0" aria-label="Perfiles de la plantilla">${rows}</div>
 </div><small class="templateNote">${templatePolicy}</small>`
}
function updateTemplateList(list,updated){
 if(JSON.stringify(teamTemplates())!==JSON.stringify(list)){
  alert('Otra pestaña ha cambiado las plantillas. Vuelve a abrir el listado.')
  return false
 }
 write(templateStore,updated)
 return true
}
function nameAvailable(list,name,key){
 if(!list.some(t=>t.key!==key&&cleanName(t.name)===cleanName(name)))return true
 $('#templateError').textContent='Ya hay una plantilla con ese nombre. Elige otro.'
 return false
}
function saveTeamTemplate(){
 let team
 try{team=captureTeam()}catch(error){sheet('Revisar organigrama','<p>'+esc(error.message)+'</p>');return}
 if(!team.agents.length){
  sheet('Guardar como plantilla','<p>Añade al menos un agente al proyecto. Dirección y Tommy ya existen en todos los equipos.</p><button type="button" class="primary" onclick="person()">Añadir agente</button>')
  return
 }
 if(!validateTemplate(team)){
  sheet('Revisar organigrama','<p>Comprueba las funciones, los proveedores, las skills y la jefatura del equipo antes de guardar.</p>')
  return
 }
 const list=teamTemplates()
 edit('Guardar como plantilla',field('Nombre de la plantilla','name')+
  '<small id="templateError" class="danger" role="alert"></small>'+templatePreview(team)+
  '<small class="templateNote">Comprueba los textos de las skills antes de guardarlos. Las fichas archivadas o eliminadas quedan fuera.</small>',d=>{
   if(!nameAvailable(list,d.name))return false
   if(!updateTemplateList(list,[...list,{key:uid(),name:d.name,...team}]))return false
   chartMessage('Plantilla «'+d.name+'» guardada. Puedes elegirla al crear un proyecto.')
  })
 form.elements.name.placeholder='Ej. Equipo de producción'
 form.elements.name.focus()
 $('form .primary').textContent='Guardar plantilla'
 modal.scrollTop=0
}
function templateGallery(){
 const list=teamTemplates()
 const cards=list.map((t,i)=>{
  const usable=validateTemplate(t)
  return `<div class="templateCard">
   <div class="row"><strong class="grow">${esc(t.name)}</strong>
    <button class="icon" data-rename="${i}" aria-label="Renombrar ${esc(t.name)}" title="Renombrar">${icon('pen')}</button>
    <button class="icon danger" data-delete="${i}" aria-label="Eliminar plantilla ${esc(t.name)}" title="Eliminar plantilla">${icon('trash')}</button>
   </div>
   ${usable?`<small>${teamSize(t)} · ${skillCount(t)} ${skillCount(t)===1?'skill':'skills'}</small>
    <div class="templateButtons">
     <button type="button" class="roster" data-apply="${i}">Aplicar aquí</button>
     <button type="button" class="primary" data-create="${i}">Nuevo proyecto ${icon('arrow',15)}</button>
    </div>`:'<small class="danger">Plantilla no válida</small>'}
  </div>`
 }).join('')
 sheet('Plantillas de equipo','<div class="templateLibrary"><p>'+(list.length?
  'Puedes añadir agentes a '+esc(projectName())+' o empezar un proyecto con una plantilla.':
  'Guarda el organigrama de este proyecto para reutilizar su equipo en otros proyectos.')+
  '</p>'+cards+'<button type="button" class="templateSave" onclick="saveTeamTemplate()">'+icon('save',16)+'Guardar como plantilla</button></div>')
 for(const btn of form.querySelectorAll('[data-rename]'))btn.onclick=()=>renameTeamTemplate(list,list[btn.dataset.rename])
 for(const btn of form.querySelectorAll('[data-delete]'))btn.onclick=()=>deleteTeamTemplate(list,list[btn.dataset.delete])
 for(const btn of form.querySelectorAll('[data-apply]'))btn.onclick=()=>applyTeamTemplate(list[btn.dataset.apply])
 for(const btn of form.querySelectorAll('[data-create]'))btn.onclick=()=>{
  const t=list[btn.dataset.create]
  if(currentTemplate(t))company(t.key)
 }
}
function renameTeamTemplate(list,t){
 edit('Renombrar plantilla',field('Nombre de la plantilla','name',t.name)+'<small id="templateError" class="danger" role="alert"></small>',d=>{
  if(nameAvailable(list,d.name,t.key)&&updateTemplateList(list,list.map(x=>x===t?{...t,name:d.name}:x)))templateGallery()
  return false
 })
}
function deleteTeamTemplate(list,t){
 edit('Eliminar plantilla','<p>¿Eliminar «'+esc(t.name)+'»? Los equipos que ya has creado se conservarán.</p>',()=>{
  if(updateTemplateList(list,list.filter(x=>x!==t)))templateGallery()
  return false
 })
 $('form .primary').textContent='Eliminar plantilla'
 $('form .primary').classList.add('deleteConfirm')
}
function applyTeamTemplate(t){
 if(!currentTemplate(t))return
 const names=teamNames(t,p)
 const renamed=t.agents.some((a,i)=>names[i]!==a.name)
 const leadChoice=p.lead!=null&&t.lead!==null?field('Jefatura del proyecto','leadChoice','keep',[
  ['keep','Mantener a '+p.people[p.lead].name],['adopt','Nombrar a '+names[t.lead]]]):''
 edit('Aplicar plantilla','<p>Se añadirán <b>'+teamSize(t)+'</b> de «'+esc(t.name)+'» a <b>'+esc(projectName())+'</b>. Se conservan el equipo y las conversaciones actuales.</p>'+
  (renamed?'<small>Hemos numerado los nombres repetidos para distinguir los nuevos perfiles.</small>':'')+
  leadChoice+templatePreview(t,names),d=>{
   if(!currentTemplate(t))return false
   const first=installTeam(p,id,t,d.leadChoice!=='keep')
   chartTab='team';chartZoom=null;chartUndo=null
   chartChanged('Se han añadido los perfiles de «'+t.name+'».',first)
  })
 if(leadChoice){
  const select=form.elements.leadChoice
  select.onchange=()=>{form.querySelector('.templateRole .tag').hidden=select.value==='keep'}
  select.onchange()
 }
 $('form .primary').textContent='Añadir '+teamSize(t)
 modal.scrollTop=0
}
