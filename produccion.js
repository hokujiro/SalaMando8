// El material audiovisual vive en el servicio local. La ficha solo guarda identificadores y texto.
const filmBox=document.createElement('dialog')
filmBox.id='filmBox'
filmBox.setAttribute('aria-label','Encargos de Tommy')
document.body.append(filmBox)
const filmStages={casting:'Revisión de recursos',vision:'Dirección visual',look:'Aprueba la dirección visual',methods:'Propuestas del equipo',blocked:'Detenido por Tommy',analysis:'Leyendo el encargo',delivery:'Integrando las entregas',planning:'Preparando propuesta',proposal:'Por aprobar',submit:'Organizando el equipo',team:'Trabajo del equipo',design:'Dirección de montaje',pilot:'Generando piloto',review:'Revisión visual',gate:'Revisa el piloto',render:'Render final',done:'Finalizado',error:'Requiere atención',cancelled:'Detenido'}
const filmBusy=j=>['casting','vision','methods','analysis','planning','submit','team','delivery','design','pilot','review','render'].includes(j.stage)
const filmRequest=(action,params={})=>request('/studio',{action,...params})
let filmJobs=[],filmVisible=null,filmURLs=[],filmWorking=false,filmChecking=false,filmReady=true
const filmButton=(action,name,kind='')=>'<button type="button" class="'+kind+'" data-film="'+action+'">'+name+'</button>'
function filmCleanup(){
 for(const url of filmURLs)URL.revokeObjectURL(url)
 filmURLs=[]
}
filmBox.onclose=()=>{filmVisible=null;filmBox.sendBrief=null;filmCleanup()}
function filmShell(title,html,job=null){
 filmCleanup()
 filmVisible=job
 if(modal.open)modal.close()
 filmBox.sendBrief=null
 filmBox.innerHTML='<div class="filmTop"><div class="grow"><small>TOMMY TOMATO</small><h2>'+esc(title)+'</h2></div>'+filmButton('home','Encargos','filmGhost')+filmButton('close',icon('close',18),'icon')+'</div><div class="filmPage">'+html+'<div role="alert" id="filmError"></div></div>'
 filmBox.querySelector('[data-film=close]').setAttribute('aria-label','Cerrar')
 if(!filmBox.open)filmBox.showModal()
 filmBox.scrollTop=0
}
function filmTimeline(push){
 if(!linked||!globalChat()||roomIndex!==null)return
 for(const j of filmJobs){
  if(j.id!==id&&j.origin!==id&&p.projectOnly)continue
  const tag=filmStages[j.stage]
  push({at:j.updated},line(current,j.updated,j.name+' · '+j.progress,tag,
   '<button class="filmLink" onclick="filmOpen(\''+j.id+'\')">'+icon('layers',16)+' Ver encargo →</button>'))
 }
}
function filmSettings(o){
 return '<div class="filmCols">'+field('Formato','ratio',o.format,[['vertical','Vertical 9∶16'],['horizontal','Horizontal 16∶9'],['cuadrado','Cuadrado 1∶1']])+
  '<label>Duración en segundos<input id="filmSeconds" type="number" min="4" max="180" value="'+o.seconds+'"></label>'+
  field('Lado corto','resolution',o.size,[[360,'360 px'],[540,'540 px'],[720,'720 px'],[1080,'1080 px']])+
  '<label>Tope del proyecto · tokens<input type="number" id="filmTokens" min="0" max="1000000000" value="'+o.tokens+'"></label></div>'+
  '<label class="check"><input id="filmGate" type="checkbox" '+(o.gate?'checked':'')+'> Quiero aprobar el piloto antes de la exportación final</label>'+
  '<label class="check"><input id="filmVoice" type="checkbox" '+(o.voice?'checked':'')+'> Añadir locución sintética en español si el guion incluye voz</label>'+
  '<small>De 4 a 180 s a 24 fps. El tope de 0 tokens desactiva la pausa por consumo. Las consultas iniciadas pueden superar el tope.</small>'
}
function filmOptions(){
 for(const k of ['#filmSeconds','#filmTokens'])if(!$(k).value||!$(k).reportValidity())throw Error('Revisa la duración y el presupuesto.')
 return {seconds:+$('#filmSeconds').value,format:$('#filmBox [name=ratio]').value,size:+$('#filmBox [name=resolution]').value,
  voice:$('#filmVoice').checked,gate:$('#filmGate').checked,tokens:+$('#filmTokens').value}
}
function filmList(){
 return (filmJobs.map(j=>filmButton('open-'+j.id,icon('layers',20)+'<span class="grow">'+esc(j.name)+'<small>'+esc(j.progress)+'</small></span><span class="filmTag">'+filmStages[j.stage]+'</span>', 'item')).join('')||'<p>Aquí aparecerán los planes y las entregas de tus equipos.</p>')
}
async function filmHome(){
 await filmRefresh()
 filmShell('Encargos','<div class="filmIntro">'+avatar(p.people[primary(p)])+'<div class="grow"><b>Trabaja con Tommy</b><small>Describe el objetivo y añade las referencias que quieras.</small></div>'+filmButton('new','＋ Nuevo encargo','primary')+'</div>'+

  '<h3>Todos los proyectos</h3>'+'<div id="filmList">'+filmList()+'</div>')
}
async function filmBlob(key,name){
 const res=await fetch('/media/'+key+'/'+name,{headers:{'X-Sala':boot}})
 if(!res.ok)throw Error('No se pudo leer el archivo de la producción.')
 return URL.createObjectURL(await res.blob())
}
function filmAttach(j){
 for(const el of filmBox.querySelectorAll('[data-asset]'))filmBlob(j.id,el.dataset.asset).then(url=>{
  if(!el.isConnected)return URL.revokeObjectURL(url)
  filmURLs.push(url);el.src=url
 }).catch(e=>{if(el.isConnected)$('#filmError').textContent=e.message})
}
function filmTeam(j){
 const editable=j.stage==='proposal'
 return '<h3>Equipo · '+j.plan.equipo.length+'</h3>'+j.plan.equipo.map((a,k)=>{
  const parent=a.jefe?j.plan.equipo[a.jefe-1].nombre:'Tommy Tomato'
  return '<div class="filmRole"><div class="row"><i class="avatar">'+castArt(normalizeCast(null,k+2))+'</i><div class="grow"><b>'+esc(a.nombre)+' · '+esc(a.rol)+'</b><small>Reporta a '+esc(parent)+'</small></div></div>'+
   '<p>'+esc(a.tarea)+'</p><details><summary>Skill y motivo de la elección</summary><p>'+esc(a.skill)+'</p><small>'+esc(a.motivo)+'</small></details>'+
   (editable?'<div class="filmCols">'+field('Proveedor','provider'+k,a.proveedor,providerOptions.filter(([k])=>j.available.includes(k)))+'<label>Modelo<input data-model maxlength="90" value="'+esc(a.modelo)+'" placeholder="Predeterminado"></label></div>':'<small>'+brands[a.proveedor]+' · '+esc(a.modelo||'Predeterminado')+'</small>')+'</div>'
 }).join('')
}
function filmShow(j){
 if(j.refs)return initiativeShow(j)
 const stage=j.stage,plan=j.plan,review=stage==='proposal',gate=stage==='gate',done=stage==='done'
 const waiting=filmBusy(j)
 const video=done?'final.mp4':gate?'piloto.mp4':''
 const outputs=j.files.filter(f=>!f.endsWith('jpg')&&(!done||f!=='final.mp4')).map(f=>filmButton('file-'+f,'↓ '+f,'filmGhost')).join('')
 const info=done?j.result:j.pilotInfo
 const currentRun=p.runs.findIndex(r=>r.key===j.runs.at(-1)?.key)
 const html='<div class="filmIntro">'+avatar(p.people[primary(p)])+'<div class="grow"><b>'+filmStages[stage]+'</b><small id="filmStatus">'+esc(j.progress)+'</small></div>'+
  (waiting?'<span class="filmSpinner"></span>':'')+'</div>'+
  (stage==='error'?'<p class="issue">'+esc(j.error)+'</p>'+filmButton('retry',j.resume==='team'?'Repetir tareas del equipo':'Reintentar este paso','primary'):'')+
  (video?'<video controls playsinline class="filmMovie" data-asset="'+video+'"></video><small>'+info.width+' × '+info.height+' · '+info.seconds+' s · MP4 con audio</small>':'')+
  (j.report?'<p class="filmInfo"><b>Revisión visual del piloto</b><br>'+esc(j.report)+'</p>':'')+
  (done?filmButton('file-final.mp4','Descargar vídeo final','primary'):'')+
  (gate?filmButton('accept','Aprobar piloto y generar el vídeo final','primary'):'')+
  (gate||done?'<details><summary>Pedir otra versión</summary><label>Descarga la versión actual si quieres conservarla. La nueva sustituirá a la anterior.<br>Indicación para el montaje<textarea id="filmNote" maxlength="1500" rows="3"></textarea></label>'+filmButton('revise','Rehacer el montaje · consume cuota','filmGhost')+'</details>':'')+
  (j.approved?'<div class="filmFoot">'+(id===j.id?filmButton('org','Ver organigrama','filmGhost')+(currentRun>=0?filmButton('track','Seguimiento del equipo','filmGhost'):''):filmButton('project','Abrir proyecto','filmGhost'))+'</div>':'')+
  (waiting?'<div class="filmRun">'+['Referencia','Equipo','Montaje','Piloto','Entrega'].map((name,k)=>'<span class="'+(k<=({analysis:0,planning:0,submit:1,team:1,design:2,pilot:3,review:3,render:4}[stage])?'filled':'')+'">'+name+'</span>').join('')+'</div>':'')+
  '<details '+(review?'open':'')+'><summary>Referencia y encargo original</summary><div class="filmRef">'+(j.files.includes('muestra.jpg')?'<img alt="Fotogramas de la referencia" data-asset="muestra.jpg">':'')+'<div><p>'+esc(j.brief)+'</p>'+(j.info?'<small>'+j.info.width+' × '+j.info.height+' · '+j.info.seconds+' s · '+j.info.cortes.length+' posibles cortes detectados</small>':'')+'</div></div></details>'+
  (plan?'<details '+(review?'open':'')+'><summary>Propuesta de Tommy</summary><h3>Lectura de la referencia</h3><p>'+esc(plan.analisis)+'</p><h3>Tratamiento</h3><p>'+esc(plan.propuesta)+'</p><h3>Criterios del piloto</h3><p>'+esc(plan.criterios)+'</p>'+filmTeam(j)+'</details>':'')+
  (review?'<label>Nombre del proyecto<input id="filmName" maxlength="90" value="'+esc(j.name)+'"></label>'+filmSettings(j.options)+
   '<div class="filmInfo"><b>Qué autorizas al aprobar</b><small>Se crea un proyecto nuevo con estos perfiles y sus skills. Los proveedores elegidos recibirán el encargo, el análisis y los informes. Tommy integrará las entregas. Codex revisará fotogramas del piloto y la referencia. Hasta '+(plan.equipo.length+5)+' consultas de producción más 4 posibles recuperaciones del equipo. Se incluye una reparación de formato y una corrección automática. Si la revisión vuelve a fallar, tú decides. Blender y FFmpeg trabajan en local, sin acceso de los agentes a tu carpeta.</small></div>'+
   '<details><summary>Cambiar la propuesta antes de crear el equipo</summary><textarea id="filmNote" rows="3" maxlength="1500" placeholder="Por ejemplo, dos modeladores y un solo proveedor"></textarea>'+filmButton('changes','Pedir otro plan · consume cuota','filmGhost')+'</details>'+
   '<div class="filmFoot">'+filmButton('approve','Aprobar equipo e iniciar producción','primary')+'</div>':'')+
  (outputs?'<details><summary>Archivos de la producción</summary><div class="filmFoot">'+outputs+'</div></details>':'')+
  (j.calls.length?'<details><summary>Consultas de coordinación</summary>'+j.calls.map(c=>'<small>'+esc(c.title)+' · '+brands[c.provider]+' · '+(c.usage?count(c.usage.total)+' tokens':'sin métricas')+'</small>').join('')+'</details>':'')+
  (waiting?filmButton('cancel','Detener producción','filmGhost'):!j.approved?filmButton('discard','Descartar propuesta y vídeo local','filmGhost'):'')
 filmShell(j.name,html,j)
 for(const el of filmBox.querySelectorAll('.filmRole select'))el.onchange=()=>el.closest('.filmRole').querySelector('[data-model]').value=''
 filmAttach(j)
}
async function filmOpen(key){
 try{filmShow(await filmRequest('get',{id:key}))}catch(e){alert(e.message)}
}
function filmRegister(j){
 if(!j.approved)return
 const key=j.id,team=j.plan.equipo
 const existing=catalog.find(c=>c.key===key)
 const person=(name,role,boss,engine)=>({name,role,boss,engine,status:'Activo',messages:[],draft:''})
 const q=existing?stored(existing):{idea:j.brief.slice(0,3000),lead:2,studio:key,projectOnly:true,profiles:{},jobs:[],review:'',rooms:[],runs:[],posts:[],votes:[],channel:[],updates:[],
    people:[person(p.people[0].name,p.people[0].role,'','codex'),{identity:TOMMY.identity,messages:[],draft:''},
      ...team.map(a=>person(a.nombre,a.rol,String(a.jefe+1),a.proveedor))],flows:[j.flow]}
 if(!existing){
  if(j.workspace)q.workspace=j.workspace
  for(const [k,a] of team.entries()){
   const member=key+':'+(k+2)
   q.people[k+2].memberId=member
   q.profiles[member]={engine:a.proveedor,model:a.modelo||'',style:'',skills:[{name:a.rol,body:a.skill}]}
  }
  // Una copia editable del flujo aprobado, ordenada desde los especialistas hasta la jefatura.
  const cols=[]
  const depth=s=>s.deps.length?1+Math.max(...s.deps.map(d=>place(j.flow.steps.find(t=>t.id===d.from)))):0
  const positions=new Map()
  function place(s){
   if(!positions.has(s.id))positions.set(s.id,depth(s))
   return positions.get(s.id)
  }
  for(const s of j.flow.steps){
   const col=place(s)
   s.x=Math.round(col)*310;s.y=(cols[Math.round(col)]||0)*164+46;cols[Math.round(col)]=(cols[Math.round(col)]||0)+1
  }
  for(const s of j.flow.steps)s.x+=48
 }
 const agents=team.map((a,k)=>({id:k+2,boss:a.jefe+1,name:a.nombre,provider:a.proveedor,model:a.modelo||''}))
 const additions=j.runs.filter(r=>!q.runs.some(s=>s.key===r.key))
 if(existing&&!additions.length)return
 for(const r of additions)q.runs.push({...r,title:'Encargo · '+j.name,events:[],persistent:true,metered:true,memoryMode:'team',
    agents,roots:[2],parallel:j.parallel||4,budget:j.flow.steps.reduce((n,s)=>n+(s.loop?.max||1),0)+4+(j.toolLimit||0)*Object.keys(j.workspace?.grants||{}).length,room:null,workflow:flowSnapshot(j.flow)})
 if(existing){
  if(id===key)save();else write(key,q)
 }else{
  const list=[...catalog,{key,name:j.name}]
  const params={[key]:{old:null,value:storageJSON(q)},list:{old:archive.list,value:JSON.stringify(list)}}
  archiveRequest('PUT','/state',params)
  archive.list=params.list.value;archive[key]=params[key].value;catalog=list
  projects.add(new Option(j.name,key))
 }
 poll()
}
async function filmRefresh(){
 if(!linked||filmChecking||!id)return
 filmChecking=true
 try{
  const {jobs,ready}=await filmRequest('list')
  filmReady=ready
  const changed=JSON.stringify(jobs)!==JSON.stringify(filmJobs)
  filmJobs=jobs
  for(const job of jobs){
   const entry=catalog.find(c=>c.key===job.id)
   const missing=job.approved&&(!entry||job.runs.length&&stored(entry).runs.every(r=>r.key!==job.runs.at(-1)?.key))
   const update=filmVisible?.id===job.id&&filmVisible.version!==job.version&&!filmWorking
   if(missing||update){
    const fresh=await filmRequest('get',{id:job.id})
    if(missing)filmRegister(fresh)
    if(update&&filmVisible?.id===job.id&&!filmWorking){
     if(filmVisible.stage===fresh.stage&&filmBusy(fresh)&&filmVisible.runs.length===fresh.runs.length&&filmVisible.boards?.length===fresh.boards?.length){
      filmVisible=fresh
      $('#filmStatus').textContent=fresh.progress
      showRoute($('#approvalDiagram'),fresh,$('#approvalDiagram')?.actor||1)
     }else filmShow(fresh)
    }
   }
  }
  await refreshAgentPlan()
  if(filmVisible?.stage==='team'&&$('#approvalDiagram'))showRoute($('#approvalDiagram'),filmVisible,$('#approvalDiagram').actor||1)
  if(changed&&$('#filmList'))$('#filmList').innerHTML=filmList()
  if(changed&&$('#log'))redraw()
 }finally{filmChecking=false}
}
filmBox.addEventListener('cancel',e=>{if(filmWorking)e.preventDefault()})
filmBox.addEventListener('click',async e=>{
 const button=e.target.closest('[data-film]')
 if(!button||filmWorking)return
 const action=button.dataset.film,j=filmVisible
 filmWorking=true
 button.disabled=true
 $('#filmError').textContent=''
 try{
  if(action==='home')return await filmHome()
  if(action==='new')return filmNew()
  if(action==='close')return filmBox.close()
  if(action.startsWith('open-'))return await filmOpen(action.slice(5))
  if(action==='send'){button.textContent='Enviando…';return await filmBox.sendBrief()}
  if(action==='project'){if(running)throw Error('Espera a que termine la consulta actual.');filmRegister(j);filmBox.close();load(j.id);return chat(1)}
  if(action==='org'){filmBox.close();return structure()}
  if(action==='track'){filmBox.close();return runDetail(p.runs.findIndex(r=>r.key===j.runs.at(-1).key))}
  if(action.startsWith('publish-'))return await publishBoard(j,+action.slice(8))
  if(action.startsWith('visit-'))return await filmRequest('open',{id:j.id,index:+action.slice(6)})
  if(action.startsWith('download-'))return downloadDelivery(j.delivery.archivos[+action.slice(9)])
  if(action.startsWith('file-')){
   const a=document.createElement('a'),name=action.slice(5)
   a.href=await filmBlob(j.id,name);a.download='Sala-'+j.id.slice(0,6)+'-'+Date.now()+'-'+name
   document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(a.href),60000);return
  }
  if(['cancel','discard'].includes(action)&&!confirm(action==='cancel'?'¿Detener el encargo y conservar los resultados actuales?':'¿Eliminar la propuesta y las copias locales de sus referencias?'))return
  const params={id:j.id,version:j.version}
  if(action==='cast'&&!confirm('Tommy revisará el plan guardado con tu cuenta. Se perderán los cambios del formulario sin aprobar. ¿Continuar?'))return
  if(action==='approve'){
   if(running)throw Error('Espera a que termine la consulta actual antes de cambiar de proyecto.')
   params.name=$('#filmName').value.trim()
   if(!params.name||catalog.some(c=>c.name.toLowerCase()===params.name.toLowerCase()))throw Error('Elige un nombre de proyecto nuevo.')
   if(j.refs)Object.assign(params,initiativeApproval())
   else {
   params.models=[...filmBox.querySelectorAll('.filmRole')].map(el=>({provider:el.querySelector('select').value,model:el.querySelector('input').value.trim()}))
   params.options=filmOptions()
   }
  }
  if(['look','relook'].includes(action)){
   params.keep=[...filmBox.querySelectorAll('[data-finding]:checked')].map(el=>+el.dataset.finding)
   params.note=$('#lookNote').value.trim()
   if(action==='relook'&&!params.note)throw Error('Escribe qué quieres cambiar de la dirección visual.')
  }
  if(['revise','changes'].includes(action)){
   params.note=$('#filmNote').value.trim()
   if(!params.note)throw Error('Escribe qué quieres cambiar.')
  }
  const fresh=await filmRequest(action,params)
  if(action==='discard')return await filmHome()
  filmRegister(fresh)
  if(action==='approve'&&!running){load(fresh.id);chat(1)}
  filmShow(fresh)
 }catch(err){$('#filmError').textContent=err.message;$('#filmError').scrollIntoView({block:'nearest'})}
 finally{filmWorking=false;button.disabled=false;if(action==='send')button.textContent='Enviar a Tommy →'}
})
if(linked)setInterval(()=>filmRefresh().catch(()=>{}),2500)
