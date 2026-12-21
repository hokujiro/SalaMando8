// Punto de entrada común. Los adjuntos solo se transfieren al enviar el encargo.
const pinsAPI=(action,body={})=>request('/pinterest',{action,...body})
function pinConnection(){
 return `<details class="pinConnect"><summary>Conectar Pinterest</summary>
  <div class="pinAuth"></div><div class="pinBrowse"></div>
  <small>Usa un token de acceso de la API de Pinterest con permiso para leer tu cuenta, tableros y pines. Solo dura esta sesión de Sala. Para crear tableros secretos necesitas también permisos de escritura y acceso a contenido secreto.</small>
  <div role="alert" class="pinNotice"></div></details>`
}
function wirePinterest(add){
 const box=filmBox.querySelector('.pinConnect')
 if(!box)return
 const auth=box.querySelector('.pinAuth'),browse=box.querySelector('.pinBrowse'),notice=box.querySelector('.pinNotice')
 let bookmark='',board='',secret=false,busy=false
 async function loadPage(next=false){
  if(!next){bookmark='';browse.innerHTML=''}
  const page=await pinsAPI(board?'pins':'boards',{bookmark,board,secret})
  if(!browse.isConnected)return
  bookmark=page.bookmark
  const grid=board?'pinGrid':''
  browse.querySelector('.pinNext')?.remove()
  if(!next)browse.innerHTML=`<div class="filmFoot">${board?'<button type="button" class="filmGhost" data-pin-act="back">← Tableros</button><button type="button" class="filmGhost" data-pin-act="all">Añadir tablero completo</button>':'<button type="button" class="filmGhost" data-pin-act="secret">'+(secret?'Ver públicos':'Ver secretos')+'</button>'}</div><div class="pinItems ${grid}"></div>`
  const list=browse.querySelector('.pinItems')
  for(const item of page.items){
   const el=document.createElement('button')
   el.type='button';el.className=board?'pinTile':'item'
   el.innerHTML=board?`<img loading="lazy" referrerpolicy="no-referrer" src="${esc(item.thumbnail)}" alt=""><span>＋ ${esc(item.name)}</span>`:esc(item.name)+' →'
   el.onclick=async()=>{
    if(busy)return
    if(item.pin){add({pin:item.pin,name:item.name,thumb:item.thumbnail});el.disabled=true;el.innerText='Añadido';return}
    board=item.id;await doing(()=>loadPage())
   }
   list.append(el)
  }
  if(!list.children.length)list.innerHTML='<small>No hay elementos accesibles aquí.</small>'
  if(bookmark)browse.insertAdjacentHTML('beforeend','<button type="button" class="pinNext inline" data-pin-act="more">Ver más</button>')
 }
 async function refresh(action='status',token=''){
  const {account}=await pinsAPI(action,{token})
  if(!box.isConnected)return
  browse.innerHTML='';board=''
  box.querySelector('summary').textContent=account?'Pinterest · @'+account:'Conectar Pinterest'
  auth.innerHTML=account?
   `<div class="row"><b class="grow">@${esc(account)}</b><button type="button" class="inline" data-pin-act="disconnect">Desconectar</button></div>`:
   `<div class="row"><input type="password" placeholder="Token de acceso de Pinterest" aria-label="Token de acceso de Pinterest" autocomplete="off"><button type="button" class="filmGhost" data-pin-act="connect">Conectar</button></div>`
  if(account&&add)await loadPage()
 }
 async function doing(fn){
  if(busy)return
  busy=true;notice.textContent='Consultando Pinterest…'
  try{await fn();notice.textContent=''}catch(e){notice.textContent=e.message}
  finally{busy=false}
 }
 box.onclick=e=>{
  const action=e.target.closest('[data-pin-act]')?.dataset.pinAct
  if(!action)return
  doing(async()=>{
   if(action==='connect'){
    const input=auth.querySelector('input'),token=input.value.trim()
    input.value=''
    return refresh(action,token)
   }
   if(action==='disconnect')return refresh(action)
   if(action==='all'){
    const selected=[],seen=new Set()
    let mark=''
    do{
     if(!box.isConnected||!box.open||filmWorking)return
     if(seen.has(mark))throw Error('Pinterest repitió una página.')
     seen.add(mark)
     const page=await pinsAPI('pins',{board,bookmark:mark})
     selected.push(...page.items.map(item=>({pin:item.pin,name:item.name,thumb:item.thumbnail})))
     notice.textContent=selected.length+' pines…'
     mark=page.bookmark
    }while(mark)
    if(!selected.length)throw Error('Este tablero no contiene imágenes accesibles.')
    add(selected);box.open=false;return
   }
   if(action==='back')board=''
   if(action==='secret')secret=!secret
   await loadPage(action==='more')
  })
 }
 box.ontoggle=()=>{if(box.open)doing(()=>refresh())}
}
function filmNew(initial=[]){
 const who=primary(p),cfg=settings(who),origin=id,brief=globalChat()?p.people[who].draft||'':''
 filmShell('Nuevo encargo',`<div class="filmIntro">${avatar(p.people[who])}<div><b>¿Qué quieres conseguir?</b>
 <small>Tommy propone el equipo, el orden del trabajo y los entregables. Podrás cambiar el plan antes de empezar.</small></div></div>
 <label>Mensaje para Tommy<textarea id="filmBrief" rows="5" maxlength="12000" placeholder="Describe el resultado que buscas, los requisitos y lo que dejas a criterio del equipo.">${esc(brief)}</textarea></label>
 <div class="briefHeading"><b>Referencias</b><small>Opcionales · <span id="refCount">0</span> añadidas</small></div>
 <div id="refRows"></div>
 <label class="filmDrop" id="filmDrop"><b>＋ Añade archivos o arrástralos aquí</b>
 <small>Imágenes, vídeos, PDF y texto · hasta 256 MiB por archivo</small>
 <input type="file" id="filmFile" multiple></label>
 <div class="refLink"><input type="url" aria-label="Enlace de referencia" id="refLink" placeholder="https://…"><button class="filmGhost" id="addLink">Añadir enlace</button><button class="filmGhost" id="addNote">＋ Nota</button></div>
 <small>Los enlaces aportan la URL y tus notas. Para analizar una página, adjunta una captura, su texto o un PDF.</small>
 ${pinConnection()}
 <label class="check"><input type="checkbox" id="wantBoard"> Pedir a Tommy y al equipo tableros visuales de sus propuestas</label>
 <div class="filmInfo"><b>Planificación con ${esc(brands[cfg.engine])}</b><small>Se envían tu mensaje, perfil de Tommy, referencias de texto, notas y enlaces. Codex analiza las imágenes, pines y muestras de 16 fotogramas por vídeo. El audio queda en el Mac. Los documentos se extractan y los lotes grandes pueden requerir varias consultas en ${esc(projectName())}. Nada se publica en Pinterest al enviar.</small></div>
 <div class="filmFoot"><span id="refStatus"></span>${filmButton('send','Enviar a Tommy →','primary')}</div>`)
 let rows=[],key=uid()
 const panel=$('#refRows'),file=$('#filmFile'),error=$('#filmError'),link=$('#refLink')
 function show(){
  $('#refCount').textContent=rows.length
  panel.innerHTML=rows.map((r,i)=>`<div class="refRow">${r.thumb?(r.video?`<video muted playsinline src="${esc(r.thumb)}"></video>`:`<img src="${esc(r.thumb)}" referrerpolicy="no-referrer" alt="">`):'<i>'+icon('layers',18)+'</i>'}
  <div><b>${i+1} · ${esc(r.name||r.url||'Nota')}</b>
  <input aria-label="Indicación para la referencia ${i+1}" maxlength="1200" data-note="${i}" placeholder="¿Qué debe tener en cuenta?" value="${esc(r.note)}"></div>
  <button type="button" aria-label="Retirar referencia ${i+1}" data-drop="${i}">×</button></div>`).join('')
 }
 panel.oninput=e=>{if(e.target.dataset.note!=null)rows[+e.target.dataset.note].note=e.target.value}
 panel.onclick=e=>{
  const k=e.target.dataset.drop
  if(k==null||filmWorking)return
  const [r]=rows.splice(+k,1)
  if(r.file&&r.thumb)URL.revokeObjectURL(r.thumb)
  show()
 }
 const add=row=>{
  if(filmWorking)return
  for(const x of Array.isArray(row)?row:[row]){
   if(!x.pin||!rows.some(r=>r.pin===x.pin))rows.push({...x,note:''})
  }
  show()
 }
 function attach(files){
  error.textContent=''
  for(const f of files){
   if(!f.size||f.size>256*1024*1024){error.textContent='Revisa el tamaño de '+f.name;continue}
   const video=f.type.startsWith('video/'),thumb=video||f.type.startsWith('image/')?URL.createObjectURL(f):''
   if(thumb)filmURLs.push(thumb)
   add({name:f.name,file:uid(),blob:f,thumb,video})
  }
 }
 if(initial.length)attach(initial)
 file.onchange=()=>{attach(file.files);file.value=''}
 $('#filmDrop').ondragover=e=>e.preventDefault()
 $('#filmDrop').ondrop=e=>{e.preventDefault();attach(e.dataTransfer.files)}
 $('#addNote').onclick=()=>{add({});panel.querySelector('.refRow:last-child input')?.focus()}
 $('#addLink').onclick=()=>{
  if(!/^https?:\/\//i.test(link.value.trim())||!link.reportValidity()){link.focus();return}
  add({url:link.value.trim()});link.value=''
 }
 link.onkeydown=e=>{if(e.key==='Enter')$('#addLink').click()}
 wirePinterest(add)
 filmBox.sendBrief=async()=>{
  const text=$('#filmBrief').value.trim(),visual=$('#wantBoard').checked
  if(!text)throw Error('Describe el encargo para Tommy.')
  if(link.value.trim())throw Error('Pulsa Añadir enlace o vacía el campo.')
  if(rows.some(r=>!r.file&&!r.pin&&!r.url&&!r.note.trim()))throw Error('Completa o retira las notas vacías.')
  if(id!==origin)throw Error('Vuelve a abrir el encargo desde tu proyecto.')
  const refs=rows.map(({blob,thumb,video,uploaded,...rest})=>rest)
  const status=$('#refStatus')
  await filmRequest('list')
  for(const [i,r] of rows.entries()){
   if(!r.file||r.uploaded)continue
   status.textContent='Copiando '+(i+1)+' de '+rows.length
   const response=await fetch('/footage/'+key+'/'+r.file,{method:'POST',headers:{'X-Sala':boot,'Content-Type':'application/octet-stream'},body:r.blob})
   if(!response.ok)throw Error('No se pudo guardar '+r.name)
   r.uploaded=true
  }
  status.textContent='Preparando el encargo…'
  const j=await filmRequest('new',{id:key,origin,owner:who,provider:cfg.engine,model:cfg.model||'',brief:text,refs,visual,
    skills:cfg.skills.map(({name,body})=>({name,body})),style:cfg.style||'',directive:latest(who)?.body||''})
  if(brief.trim()===text&&p.people[who].draft===brief){p.people[who].draft='';save();redraw()}
  filmShow(j)
 }
 $('#filmBrief').focus()
}

let initiativeDraft
// La elección original de Tommy sigue señalada aunque Dirección cambie el modelo o reordene el equipo.
const tommyModels=new WeakMap()
function initiativeEditor(j){
 const plan=initiativeDraft,people=plan.equipo,steps=plan.pasos,root=$('#initiativeEditor')
 previewRoute(j)
 drawGrants(people)
 const actors=people.map((a,i)=>[i+1,(i+1)+' · '+a.nombre])
 const number=(key,label,value,max=1000000000)=>`<label>${label}<input type="number" min="1" max="${max}" data-property="${key}" value="${value}"></label>`
 const input=(key,title,value,max=70)=>`<label>${title}<input data-property="${key}" maxlength="${max}" value="${esc(value)}"></label>`
 const area=(key,title,value,max=2200)=>`<label>${title}<textarea rows="3" maxlength="${max}" data-property="${key}">${esc(value)}</textarea></label>`
 const select=(key,title,value,list)=>field(title,key,value,list).replace('<select ','<select data-property="'+key+'" ')
 const picker=(key,provider,value,title,owner)=>`<label>${title}<select data-property="${key}">${listModels(provider,value||'',j.models,tommyModels.get(owner)||'')}</select><input data-property="${key}" placeholder="Identificador personalizado" hidden maxlength="90"></label>`
 root.innerHTML=`<div class="filmCols">${picker('modeloTommy',j.provider,plan.modeloTommy,'Modelo de Tommy',plan)}${number("tokensTommy","Tokens de Tommy",plan.tokensTommy)}</div>
 <label>Dirección visual<select data-property="directorVisual">${[[0,'Sin dirección visual'],...actors].map(([v,t])=>`<option value="${v}" ${v===plan.directorVisual?'selected':''}>${esc(t)}</option>`).join('')}</select></label>
 <small>Antes de que el equipo produzca nada, esta persona busca ejemplos en Pinterest, Google, TikTok o YouTube y te propone la dirección visual. Con tu visto bueno, responde de que sus subordinados la cumplan.</small><div class="briefHeading"><b>Equipo · ${people.length}</b><button class="filmGhost" data-edit="person">＋ Agente</button></div>
 ${people.map((a,i)=>`<details class="filmRole" data-role="${i}"><summary>${i+1}. ${esc(a.nombre)} · ${esc(a.rol)}<small>Reporta a ${esc(a.jefe?people[a.jefe-1].nombre:'Tommy Tomato')} · ${esc(brands[a.proveedor])} · ${esc(a.modelo||'Predeterminado')}</small></summary>
 <p>${esc(a.motivo)}</p><div class="filmCols">${input('nombre','Nombre',a.nombre)}${input('rol','Rol',a.rol)}
 ${select('jefe','Responsable',a.jefe,i?actors.slice(0,i):[[0,'Tommy Tomato']])}
 ${select('proveedor','Proveedor',a.proveedor,providerOptions.filter(([k])=>j.available.includes(k)))}
 ${picker('modelo',a.proveedor,a.modelo,'Modelo del agente',a)}${number('tokens','Tokens estimados',a.tokens)}</div><small class="modelReason">${esc(a.razonModelo||'')}</small>${area('skill','Skill del agente',a.skill)}
 ${i?'<button class="inline" data-edit="removePerson">Retirar y reasignar a su responsable</button>':''}</details>`).join('')}
 <div class="briefHeading"><b>Plan de trabajo · ${steps.length} pasos</b><button class="filmGhost" data-edit="step">＋ Paso</button></div>
 <small>Los pasos esperan a que terminen todas sus dependencias. Dos agentes disponibles pueden trabajar en paralelo.</small>
 ${steps.map((s,i)=>`<details class="planStep" data-step-index="${i}"><summary>${i+1}. ${esc(s.titulo)}<small>${esc(people[s.agente-1].nombre)} · ${s.depende.length?'Después de '+s.depende.join(', '):'Sin dependencias'}</small></summary>
 <div class="filmCols">${input('titulo','Paso',s.titulo,90)}${select('agente','Agente',s.agente,actors)}</div>
 ${area('tarea','Instrucciones y resultado',s.tarea,2900)}${select('blender','Ejecución en Blender',s.blender||'',[['','Sin código'],['modulo','Módulo 3D · ejecutar y revisar'],['escena','Escena integrada · ejecutar y revisar']])}${number('vueltas','Máximo de vueltas · cada una termina con el OK o el rechazo de '+esc(people[s.agente-1].jefe?people[people[s.agente-1].jefe-1].nombre:'Tommy Tomato'),s.vueltas,8)}${area('control','Pregunta de control',s.control,500)}
 ${i?'<b>Depende de</b>':''}
 ${steps.slice(0,i).map((t,k)=>`<label class="check"><input type="checkbox" data-dep="${k+1}" ${s.depende.includes(k+1)?'checked':''}> ${k+1}. ${esc(t.titulo)}</label>`).join('')}
 <div class="filmFoot">${i?'<button class="inline" data-edit="up">Subir</button>':''}${i+1<steps.length?'<button class="inline" data-edit="down">Bajar</button>':''}
 <button class="inline" data-edit="removeStep">Eliminar paso</button></div></details>`).join('')}`
 const row=el=>el.closest('details')
 const item=el=>el.dataset.role!=null?people[+el.dataset.role]:steps[+el.dataset.stepIndex]
 const refresh=()=>{
  const keys=[...root.querySelectorAll('details[open]')].map(item)
  initiativeEditor(j)
  for(const el of root.querySelectorAll('details'))el.open=keys.includes(item(el))
 }
 root.oninput=e=>{
  const el=e.target,k=el.dataset.property,a=['tokensTommy','modeloTommy','directorVisual'].includes(k)?plan:item(row(el))
  if(el.tagName==='SELECT'&&el.value===':custom'){
   el.nextElementSibling.hidden=false;el.nextElementSibling.focus()
   a[k]='';return
  }
  if(k)a[k]=['agente','jefe','tokensTommy','tokens','vueltas','directorVisual'].includes(k)?+el.value:el.value
  if(k==='proveedor'){a.modelo='';row(el).querySelector('[data-property=modelo]').value=''}
  if(el.dataset.dep)a.depende=[...row(el).querySelectorAll('[data-dep]:checked')].map(x=>+x.dataset.dep)
  previewRoute(j)
 }
 root.onclick=e=>{
  const action=e.target.dataset.edit
  if(!action)return
  const el=row(e.target)
  const n=el?+(el.dataset.role??el.dataset.stepIndex):0
  let inserted
  if(action==='person'){
   if(people.length>=10)return alert('Hasta diez perfiles por plan.')
   people.push({nombre:'Agente '+(people.length+1),rol:'Especialista',jefe:1,proveedor:j.provider,modelo:'',motivo:'Añadido por Dirección',skill:'',tokens:8000})
   inserted='.filmRole'
  }
  if(action==='step'){
   if(steps.length>=32)return alert('Hasta 32 pasos.')
   steps.push({titulo:'Nuevo paso',agente:people.length,tarea:'',depende:[],vueltas:1,control:''})
   inserted='.planStep'
  }
  if(action==='removePerson'){
   const boss=people[n].jefe
   const move=k=>k===n+1?boss:k>n+1?k-1:k
   people.splice(n,1);people.forEach(a=>a.jefe=move(a.jefe));steps.forEach(s=>s.agente=move(s.agente))
   plan.directorVisual=move(plan.directorVisual)
  }
  if(action==='removeStep'){
   if(steps.length===1)return alert('Conserva al menos un paso.')
   steps.splice(n,1)
   steps.forEach(s=>s.depende=s.depende.filter(k=>k!==n+1).map(k=>k>n+1?k-1:k))
  }
  if(action==='up'||action==='down'){
   const m=action==='up'?n-1:n+1
   if(steps[Math.max(n,m)].depende.includes(Math.min(n,m)+1))return alert('Quita primero la dependencia entre ambos pasos.')
   ;[steps[m],steps[n]]=[steps[n],steps[m]]
   steps.forEach(s=>s.depende=s.depende.map(k=>k===m+1?n+1:k===n+1?m+1:k))
  }
  initiativeEditor(j)
  if(inserted){
   const el=[...root.querySelectorAll(inserted)].at(-1)
   el.open=true;el.scrollIntoView({block:'center'})
  }
 }
 root.onchange=e=>{if(e.target.value!==':custom'&&(e.target.tagName==='SELECT'||e.target.dataset.dep))refresh()}
 root.ontoggle=null
 root.querySelectorAll('details').forEach(el=>{
  el.ontoggle=()=>{
   if(!el.open&&el.isConnected&&el.dataset.edited)refresh()
  }
  el.oninput=()=>el.dataset.edited='1'
 })
}
function initiativeApproval(){
 const plan=initiativeDraft
 if([plan.tokensTommy,...plan.equipo.map(a=>a.tokens)].some(n=>!Number.isInteger(n)||n<1||n>1e9))throw Error('Revisa los tokens estimados de cada perfil.')
 if(plan.pasos.some(s=>!Number.isInteger(s.vueltas)||s.vueltas<1||s.vueltas>8||!s.control.trim()))throw Error('Cada paso necesita un control y entre una y ocho vueltas.')
 if($('#enableRender'))plan.video=$('#enableRender').checked
 plan.nombre=$('#filmName').value.trim()
 for(const k of ['propuesta','criterios','entrega'])plan[k]=$('#goal-'+k).value.trim()
 if(!plan.propuesta||!plan.criterios||!plan.entrega)throw Error('Completa el objetivo, los criterios y la entrega.')
 for(const [i,a] of plan.equipo.entries()){
  if(!a.nombre.trim()||!a.rol.trim()||!a.skill.trim())throw Error('Completa el nombre, el rol y la skill del agente '+(i+1)+'.')
  if(!plan.pasos.some(s=>s.agente===i+1))throw Error('Asigna un paso a '+a.nombre+' o retira ese perfil.')
 }
 if(plan.pasos.some(s=>!s.titulo.trim()||!s.tarea.trim()))throw Error('Completa los títulos e instrucciones de todos los pasos.')
 const tokens=$('#filmTokens')
 if(!tokens.value||!tokens.reportValidity())throw Error('Revisa el presupuesto.')
 return {...projectAccess(plan),plan,allowBlender:plan.pasos.some(s=>!!s.blender),parallel:+$('#parallelInitiative').value,models:plan.equipo.map(a=>({provider:a.proveedor,model:a.modelo.trim()})),
  options:plan.video?filmOptions():{tokens:+tokens.value}}
}

function artCard(card){
 const shape=([kind,x,y,w,h,k])=>{
  const fill=card.colores[k]
  if(kind==='circulo')return `<ellipse cx="${x+w/2}" cy="${y+h/2}" rx="${Math.abs(w/2)}" ry="${Math.abs(h/2)}" fill="${fill}"/>`
  if(kind==='triangulo')return `<polygon points="${x},${y+h} ${x+w/2},${y} ${x+w},${y+h}" fill="${fill}"/>`
  return `<rect x="${x}" y="${y}" width="${Math.abs(w)}" height="${Math.abs(h)}" fill="${fill}"/>`
 }
 return `<svg xmlns="http://www.w3.org/2000/svg" width="600" height="600" viewBox="0 0 100 100"><rect width="100" height="100" fill="${card.colores[0]}"/>${card.formas.map(shape).join('')}${card.colores.map((c,i)=>`<rect y="${card.formas.length?94:0}" height="100" x="${i*100/card.colores.length}" width="${101/card.colores.length}" fill="${c}"/>`).join('')}</svg>`
}
function initiativeBoards(j){
 if(!j.boards.length)return ''
 const ready=j.approved&&['gate','done'].includes(j.stage)
 return `<div class="boardList">${j.boards.map((board,k)=>{
  const post=j.publications[k]
  return `<div class="briefHeading"><b>${esc(board.titulo)}</b><small>${esc(board.autor)}</small></div>
  <div class="cardGrid">${board.tarjetas.map(c=>{
   const ref=j.refs[c.ref-1]
   return `<div class="concept">${ref?.preview?`<img data-asset="${ref.preview}" alt="${esc(ref.name)}"><small>Referencia ${c.ref} · ${ref.pin?'Pinterest':'local'}</small>`:''}
   ${ref?.pin?'':artCard(c)}<b>${esc(c.titulo)}</b><p>${esc(c.nota)}</p></div>`
  }).join('')}</div>
  ${post?`<small>${post.pending?'Comprueba el estado en Pinterest':'Tablero creado'} · ${post.done} de ${board.tarjetas.length} pines</small>${post.board?`<input readonly value="ID de tablero · ${esc(post.board)}" aria-label="Identificador del tablero">`:''}`:
  ready?filmButton('publish-'+k,'Crear tablero secreto en Pinterest','filmGhost'):''}`
 }).join('')}${ready?pinConnection():''}</div>`
}
async function publishBoard(j,index){
 const {account}=await pinsAPI('status')
 if(!account){filmBox.querySelector('.pinConnect').open=true;throw Error('Conecta tu cuenta de Pinterest antes de guardar el tablero.')}
 const board=j.boards[index]
 const label=board.tarjetas.map(c=>j.refs[c.ref-1]?.pin?'Pin '+j.refs[c.ref-1].pin:'Boceto «'+c.titulo+'» con su nota').join('\n')
 if(!confirm('¿Crear «'+board.titulo+'» como tablero secreto en @'+account+' y guardar estos elementos?\n\n'+label+'\n\nSolo se enviarán los pines seleccionados y las composiciones de color y formas con su texto. Los archivos originales locales quedan fuera. Revisa las notas antes de confirmar.'))return
 const images=await Promise.all(board.tarjetas.map(async c=>{
  if(j.refs[c.ref-1]?.pin)return null
  const img=new Image(),url=URL.createObjectURL(new Blob([artCard(c)],{type:'image/svg+xml'}))
  try{
   img.src=url;await img.decode()
   const canvas=document.createElement('canvas');canvas.width=canvas.height=600
   canvas.getContext('2d').drawImage(img,0,0)
   return canvas.toDataURL('image/jpeg',.9).split(',')[1]
  }finally{URL.revokeObjectURL(url)}
 }))
 try{
  await filmRequest('publish',{id:j.id,version:j.version,index,account,images,confirm:true})
 }finally{await filmOpen(j.id)}
}
function downloadDelivery(file){
 const url=URL.createObjectURL(new Blob([file.contenido],{type:'application/octet-stream'}))
 const a=document.createElement('a');a.href=url;a.download=file.nombre
 document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),60000)
}


function lookPanel(j){
 const look=j.look,pending=j.stage==='look'
 if(!look||j.stage==='vision')return ''
 const who=j.plan.equipo[j.plan.directorVisual-1]?.nombre||'Dirección creativa'
 const style=[['formas','Formas'],['materiales','Materiales'],['luz','Luz'],['camara','Cámara'],['evitar','Evitar']].filter(([k])=>look[k])
 const cards=look.hallazgos.map((h,k)=>`<div class="concept">${h.preview?`<img data-asset="${h.preview}" alt="">`:''}<b>${esc(h.titulo)}</b>
  <small>${esc(h.fuente||new URL(h.url).hostname)}${h.ref?' · Referencia '+h.ref:''}</small><p>${esc(h.tomar)}</p>
  ${filmButton('visit-'+k,'Abrir en el navegador ↗','inline')}
  ${pending?`<label class="check"><input type="checkbox" data-finding="${k}" checked> Se parece a lo que quiero</label>`:''}</div>`).join('')
 const body=`<p>${esc(look.concepto)}</p><div class="lookPalette">${look.paleta.map(c=>`<i style="background:${c}" title="${c}"></i>`).join('')}</div>
 ${style.map(([k,t])=>`<p><b>${t}</b> · ${esc(look[k])}</p>`).join('')}
 ${cards?`<div class="cardGrid">${cards}</div>`:'<small>Sin ejemplos de la web. El proveedor no devolvió páginas válidas.</small>'}
 ${look.nota?'<p><b>Tu nota</b> · '+esc(look.nota)+'</p>':''}`
 if(!pending)return `<details><summary>Dirección visual aprobada · ${esc(who)}</summary>${body}</details>`
 return `<h3>Dirección visual de ${esc(who)}</h3>
 <small>Nadie ha empezado a producir. Desmarca los ejemplos que no encajan. Los que dejes pasan a ser referencias del proyecto para todo el equipo y ${esc(who)} responderá de que sus subordinados sigan esta dirección.</small>${body}
 <label>Nota para el equipo o cambios que pides · opcional al aprobar<textarea id="lookNote" rows="3" maxlength="1000" placeholder="Por ejemplo, más oscuro, sin texto en pantalla, cámara más lenta"></textarea></label>
 <div class="filmFoot">${filmButton('relook','Pedir otra propuesta · consume cuota','filmGhost')}${filmButton('look','Dar el OK e iniciar el trabajo','primary')}</div>`
}
function initiativeShow(j){
 const plan=j.plan,stage=j.stage,edit=stage==='proposal',final=stage==='done',pilot=stage==='gate',busy=filmBusy(j)
 const detail=j.delivery,media=plan?.video&&(final||pilot),sample=j.refs.find(r=>r.seconds)
 const idx=p.runs.findIndex(r=>r.key===j.runs.at(-1)?.key)
 const output=(j.files||[]).filter(f=>!f.endsWith('.jpg')).map(f=>filmButton('file-'+f,'↓ '+f,'filmGhost')).join('')
 const fieldArea=(k,label)=>edit?`<label>${label}<textarea maxlength="2600" rows="3" id="goal-${k}">${esc(plan[k])}</textarea></label>`:`<h4>${label}</h4><p>${esc(plan[k])}</p>`
 const proposal=plan?`<details ${edit?'open':''}><summary>Propuesta de Tommy</summary><p>${esc(plan.analisis)}</p>
 ${edit?`<label>Nombre del proyecto<input id="filmName" maxlength="90" value="${esc(j.name)}"></label>`:''}
 ${fieldArea('propuesta','Enfoque')+fieldArea('entrega','Entrega esperada')+fieldArea('criterios','Criterios de aceptación')}
 ${edit?'<div id="initiativeEditor"></div>':plan.pasos.map((s,i)=>`<p><b>${i+1} · ${esc(s.titulo)} · ${esc(plan.equipo[s.agente-1].nombre)}</b><br>${esc(s.tarea)}</p>`).join('')}</details>`:''
 const controls=edit?`<div class="briefHeading"><b>Ejecución</b></div>
 <details id="accessOptional"><summary>Carpeta, herramientas y permisos · opcional</summary>
 <small>Los agentes con permiso trabajan en copias independientes. Sus proveedores pueden recibir el contenido y las salidas. Revisa y aplica cada cambio desde Seguimiento.</small>
 <div class="refLink"><input id="initiativePath" placeholder="/Users/…/Proyecto" aria-label="Carpeta del encargo"><button class="filmGhost" id="initiativePick">Elegir carpeta</button></div>
 <div id="initiativeGrants"></div><small>Solo autoriza órdenes de confianza, una por línea. Se ejecutan sin red en una copia desechable.</small>
 <div class="filmCols"><label>Comandos autorizados<textarea id="initiativeCommands"></textarea></label><label>Pruebas autorizadas<textarea id="initiativeTests"></textarea></label></div>
 <label>Operaciones por agente<input id="initiativeLimit" type="number" value="8" min="1" max="24"></label></details>
 <label>Máximo de agentes en paralelo<select id="parallelInitiative">${[1,2,3,4].map(n=>`<option ${n===4?'selected':''}>${n}</option>`).join('')}</select></label>
 ${plan.video?`<label class="check"><input type="checkbox" checked id="enableRender"> Incluir el render propuesto con Blender y FFmpeg</label>
 <small>El equipo revisa el diseño y los documentos antes del render. Después, Tommy revisa fotogramas del piloto y Sala comprueba el formato, la duración y la presencia de audio en el MP4. Si activas Blender en los pasos, el render usa la escena integrada aprobada. Sin esos pasos usa el generador de Sala.</small>
 ${filmSettings({seconds:Math.max(4,Math.min(180,Math.round(sample?.seconds||30))),format:sample?.width>sample?.height?'horizontal':'vertical',size:Math.min(sample?.width,sample?.height)>540?720:540,gate:false,voice:true,tokens:0})}`:
 '<label>Tope del proyecto en tokens · 0 sin límite<input type="number" id="filmTokens" value="0" min="0" max="1000000000"></label>'}
 <div class="filmInfo"><b>Quién da el OK en cada vuelta</b><small>El agente ejecuta su código en Blender, ve el render y lo corrige él mismo hasta tres veces por pase. Cuando está conforme, su jefe directo revisa la entrega y solo su visto bueno libera el paso. Tommy revisa a la jefatura. Cada rechazo consume una vuelta. Si se agotan, la entrega se detiene con incidencia.</small>
 <small id="blenderNotice"></small><small>Las referencias se comparten dentro del proyecto. Codex recibe imágenes, muestras del vídeo y vistas de Blender. Los demás proveedores reciben la lectura y los datos. El audio original queda en el Mac.</small></div>
 <div class="filmInfo"><b>Al aprobar</b><small>Si hay dirección visual, primero verás su propuesta con ejemplos de la web y nada empieza hasta tu visto bueno. La búsqueda la hace el proveedor de esa persona. Después cada agente propondrá su método. Tommy puede pedir una corrección y decidirá si lo aprueba. Si sigue habiendo un impedimento, detendrá el trabajo. El equipo continúa automáticamente tras la revisión. Los proveedores seleccionados recibirán el objetivo, el análisis, extractos y notas de las referencias y las entregas necesarias. El acceso a archivos y herramientas está desactivado salvo que concedas permisos. Cualquier publicación en Pinterest requerirá tu confirmación.</small></div>
 ${filmButton('cast','Pedir a Tommy modelos y recursos · consume cuota','filmGhost')}
 <details><summary>Pedir a Tommy que replantee el encargo</summary><textarea rows="3" id="filmNote" maxlength="1500" placeholder="Indica qué quieres cambiar en el enfoque, los perfiles o las herramientas."></textarea>
 ${filmButton('changes','Pedir otro plan · consume cuota','filmGhost')}</details>
 <div class="filmFoot">${filmButton('approve','Aprobar equipo e iniciar trabajo','primary')}</div>`:''
 filmShell(j.name,`<div class="filmIntro">${avatar(p.people[primary(p)])}<div class="grow"><b>${filmStages[stage]}</b><small id="filmStatus">${esc(j.progress)}</small></div>${busy?'<span class="filmSpinner"></span>':''}</div>
 ${stage==='error'?'<p class="issue">'+esc(j.error)+'</p>'+filmButton('retry',j.resume==='team'?'Repetir tareas del equipo':'Reintentar este paso','primary'):''}
 ${j.approved?'<div class="filmFoot">'+(id===j.id?filmButton('org','Ver organigrama','filmGhost')+(idx>=0?filmButton('track','Seguimiento del equipo','filmGhost'):''):filmButton('project','Abrir proyecto','filmGhost'))+'</div>':''}
 ${detail&&(final||pilot)?`<h3>Entrega de Tommy</h3><p>${esc(detail.resumen)}</p><p><b>Verificación</b><br>${esc(detail.verificacion)}</p>${detail.pendientes?'<p class="issue"><b>Pendiente</b><br>'+esc(detail.pendientes)+'</p>':''}
 ${detail.archivos.map((f,i)=>`<details><summary>${esc(f.nombre)}</summary><pre class="fileBody">${esc(f.contenido)}</pre></details>${filmButton('download-'+i,'↓ '+esc(f.nombre),'filmGhost')}`).join('')}`:''}
 ${media?`<video controls playsinline class="filmMovie" data-asset="${final?'final':'piloto'}.mp4"></video><p>${esc(j.report)}</p>
 ${pilot?filmButton('accept','Aprobar piloto y generar el vídeo final','primary'):filmButton('file-final.mp4','Descargar vídeo final','primary')}`:''}
 ${pilot||final?`<details><summary>Solicitar cambios en la entrega</summary><small>Guarda los archivos actuales antes de sustituirlos. Tommy reutilizará los informes del equipo.</small><textarea rows="3" maxlength="1500" id="filmNote"></textarea>${filmButton('revise','Revisar entrega · consume cuota','filmGhost')}</details>`:''}
 ${stage==='blocked'?'<p class="issue">'+esc(j.report)+'</p>':''}
 ${lookPanel(j)}
 ${plan?'<div id="approvalDiagram"></div>':''}
 ${initiativeBoards(j)}
 <details><summary>Encargo inicial · ${j.refs.length} referencias</summary><p>${esc(j.brief)}</p>
 <div class="cardGrid">${j.refs.map((r,i)=>`<div class="concept">${r.preview?`<img data-asset="${r.preview}" alt="">`:''}<b>${i+1} · ${esc(r.name)}</b><small>${esc(r.url||r.lectura||r.caption||'')}</small><p>${esc(r.note)}</p></div>`).join('')}</div></details>
 ${proposal}${controls}
 ${output?'<details><summary>Archivos del proyecto</summary><div class="filmFoot">'+output+'</div></details>':''}
 ${j.calls.length?'<details><summary>Consumo de coordinación</summary>'+j.calls.map(c=>'<small>'+esc(c.title)+' · '+brands[c.provider]+' · '+(c.usage?count(c.usage.total)+' tokens':'sin métricas')+'</small>').join('')+'</details>':''}
 ${busy?filmButton('cancel','Detener encargo','filmGhost'):!j.approved?filmButton('discard','Descartar propuesta y copias locales','filmGhost'):''}`,j)
 if(plan&&!edit)showRoute($('#approvalDiagram'),j)
 if(edit){
  initiativeDraft=JSON.parse(JSON.stringify(plan))
  initiativeDraft.directorVisual??=+(plan.video||plan.pasos.some(s=>!!s.blender))
  tommyModels.set(initiativeDraft,plan.modeloTommy||'')
  for(const a of initiativeDraft.equipo)tommyModels.set(a,a.modelo||'')
  initiativeEditor(j)
  $('#initiativePick').onclick=async()=>{
   try{const result=await request('/folder',{});if(result.root&&$('#initiativePath'))$('#initiativePath').value=result.root}
   catch(e){alert(e.message)}
  }
 }
 wirePinterest()
 filmAttach(j)
}


// Guardar permisos por objeto impide transferirlos accidentalmente al retirar o reordenar roles.
const initiativeRights=new WeakMap()
function drawGrants(people){
 const root=$('#initiativeGrants')
 root.innerHTML=people.map((a,i)=>`<div class="agentAccess"><b>${esc(a.nombre)}</b><div>${Object.entries(grantsLabels).map(([k,title])=>`<label class="check"><input type="checkbox" data-perm="${k}" ${initiativeRights.get(a)?.includes(k)?'checked':''}> ${title}</label>`).join('')}</div></div>`).join('')
 root.onchange=e=>{
  const row=e.target.closest('.agentAccess'),key=e.target.dataset.perm
  const mark=(k,value)=>row.querySelector('[data-perm="'+k+'"]').checked=value
  if(e.target.checked){
   mark('read',true)
   if(key==='commit'){mark('git',true);mark('write',true)}
  }else if(key==='read')Object.keys(grantsLabels).forEach(k=>mark(k,false))
  else if(['write','git'].includes(key))mark('commit',false)
  const who=people[[...root.children].indexOf(row)]
  initiativeRights.set(who,[...row.querySelectorAll('input:checked')].map(el=>el.dataset.perm))
 }
}
function projectAccess(plan){
 const root=$('#initiativePath').value.trim(),grants={},summary=[]
 plan.equipo.forEach((a,i)=>{
  const rights=initiativeRights.get(a)
  if(rights?.length){grants[i+2]=rights;summary.push(a.nombre+' · '+accessSummary(rights))}
 })
 if(!root&&!summary.length)return {}
 if(!root||!summary.length)throw Error('Indica una carpeta y concede permisos o quita ambos para continuar sin acceso.')
 const commands=recipeLines($('#initiativeCommands').value),tests=recipeLines($('#initiativeTests').value)
 const toolLimit=+$('#initiativeLimit').value
 if(!Number.isInteger(toolLimit)||toolLimit<1||toolLimit>24)throw Error('Elige entre 1 y 24 operaciones por agente.')
 if(!confirm('¿Permitir el acceso de estos agentes a copias de '+root+'?\n\n'+summary.join('\n')+'\n\n'+[...commands,...tests].join('\n')))throw Error('Acceso sin confirmar. No se inició el encargo.')
 return {workspace:{root,grants,commands,tests},toolLimit}
}
