// Ilustraciones vectoriales originales. Solo los parámetros visuales se guardan en el perfil.
const cast={
 shape:['Tomate','Gota','Flor','Gato','Fantasma','Nube','Conejo','Estrella','Cubo','Corazón','Osito','Planeta'],
 eyes:['Brillantes','Curiosos','Felices','Guiño','Soñadores','Estrellas','Concentrados','Grandes'],
 mouth:['Sonrisa','Risa','Gatito','Asombro','Tranquilo','Lengua','Picardía','Sin boca'],
 extra:['Nada','Gafas','Auriculares','Brote','Corona','Lazo','Pecas','Gafas de sol'],
 pattern:['Liso','Degradado','Lunares','Cuadrícula','Rayos','Destellos']
}
const pigments=['#ff5345','#ff8d42','#ffcb40','#d1ed5e','#58d9a8','#48c7e9','#6098ff','#9474f9','#cf88f7','#ff87b5','#ffe6c3','#f7f5ff']
const papers=['#ffdfd3','#ffeac6','#fff4bd','#e3f6c1','#c4f5dc','#cbf5fb','#d5e6ff','#ded8ff','#f4ddff','#ffddef','#f4f3ef','#293049']
const inkColors=['#302238','#713744','#975634','#2a605d','#254474','#513695','#f7f1ff','#111111']
const castProfiles=[[10,10,0,0,1],[0,0,0,0,0],[7,2,2,1,0],[4,7,0,5,2],[11,5,1,3,0],[2,9,3,0,0],[8,4,0,2,1],[3,1,0,2,0],[5,11,4,0,3],[6,8,7,0,5],[1,6,6,4,0],[9,9,5,0,0]]
const castDefault=i=>{
 const [shape,color,eyes,mouth,extra]=castProfiles[i%castProfiles.length]
 return {shape,color:pigments[color],bg:papers[color===11?6:color],ink:inkColors[0],eyes,mouth,extra,pattern:0}
}
function normalizeCast(raw,i){
 const a=castDefault(i)
 if(!raw)return a
 for(const [k,choices] of Object.entries(cast))if(Number.isInteger(raw[k])&&choices[raw[k]])a[k]=raw[k]
 for(const k of ['color','bg','ink'])if(/^#[0-9a-f]{6}$/i.test(raw[k]))a[k]=raw[k]
 if(typeof raw.photo==='string'&&raw.photo.length<250000&&/^data:image\/jpeg;base64,[a-z0-9+/=]+$/i.test(raw.photo))a.photo=raw.photo
 return a
}
function castFor(i,q=p){
 const tommy=i===primary(q)
 const raw=tommy?JSON.parse(archiveRead(prefix+profileKey)||'{}').appearance:q.people[i]?.appearance
 return normalizeCast(raw,tommy?1:i)
}
const castBodies=[
 'M60 28C28 15 9 38 14 71C18 98 39 108 60 105C88 110 107 92 107 63C107 39 88 16 60 28Z',
 'M60 11C53 13 34 31 24 48C-7 99 60 126 95 94C126 65 78 21 60 11Z',
 'M60 26C79 0 101 21 93 40C121 39 121 77 98 78C110 102 78 117 61 98C49 119 14 106 23 80C-2 79 1 43 26 42C16 20 44 3 60 26Z',
 'M19 48L19 20Q20 9 30 16L48 29Q60 26 72 29L91 16Q101 9 101 20L101 49C126 128 -8 128 19 48Z',
 'M16 62C16 4 104 4 104 62L107 96Q106 111 92 102L82 96Q78 94 72 101Q60 114 48 101Q43 95 38 96L28 102Q12 112 13 96Z',
 'M29 97C-1 96 -2 54 22 51C21 32 34 24 48 28C64 5 97 20 94 48C123 49 125 96 94 97Z',
 'M22 51C6 -5 43 -13 50 36Q60 33 70 36C78 -13 113 -6 98 51C133 124 -13 124 22 51Z',
 'M48 21Q60 -1 72 21L82 36L102 39Q121 42 108 59L94 74L97 95Q100 114 80 105L60 96L40 105Q20 114 23 95L26 74L12 59Q-1 42 18 39L38 36Z',
 'M15 49Q15 20 44 20H76Q105 20 105 49V77Q105 106 76 106H44Q15 106 15 77Z',
 'M60 33C30 -9 -18 44 26 84L48 102Q60 111 72 102L94 84C138 44 90 -9 60 33Z',
 'M23 45C-5 20 33 0 44 26Q60 22 76 26C88 0 125 20 97 45C136 128 -16 128 23 45Z',
 'M18 62a42 42 0 1 0 84 0a42 42 0 1 0 -84 0Z'
]
const castMouths=[
 '<path d="M53 74Q60 82 67 74"/>',
 '<path fill="currentColor" d="M51 73Q60 75 69 73Q67 86 60 85Q53 86 51 73Z"/><path stroke="none" fill="#ff928f" d="M55 81Q60 76 65 81Q60 87 55 81"/>',
 '<path d="M49 73Q54 82 60 74Q66 82 71 73"/>',
 '<ellipse cx="60" cy="77" rx="4" ry="5" fill="currentColor"/>',
 '<path d="M55 76H65"/>',
 '<path fill="#f58993" d="M56 75V79C56 88 66 88 66 79V75"/><path d="M52 74Q60 77 68 74"/>',
 '<path d="M53 78Q64 79 67 72"/>',''
]
const castExtras=[
 '',
 '<g fill="#fff" fill-opacity=".09" stroke="currentColor" stroke-width="2.8"><circle cx="42" cy="59" r="13"/><circle cx="78" cy="59" r="13"/><path d="M55 58Q60 55 65 58"/></g>',
 '<path d="M14 61C14 0 106 0 106 61" fill="none" stroke="#37344e" stroke-width="7"/><g fill="#37344e"><rect x="7" y="51" width="15" height="31" rx="7"/><rect x="98" y="51" width="15" height="31" rx="7"/></g><path stroke="#8887bc" stroke-width="3" stroke-linecap="round" d="M12 59v12M108 59v12"/>',
 '<path d="M60 35Q62 12 41 13Q39 29 60 26Q77 32 82 9Q65 7 60 26Z" fill="#31875b"/><path d="M59 27Q66 10 82 9Q80 25 59 27" fill="#9adc56"/>',
 '<path d="M43 32L39 12L53 19L60 5L68 19L81 12L77 32Z" fill="#ffcf44" stroke="#ed9633" stroke-width="2.2" stroke-linejoin="round"/><circle cx="60" cy="23" r="3" fill="#fff5a8"/>',
 '<path d="M80 30Q54 5 62 43Q65 52 81 37Q100 56 103 42Q106 7 80 30" fill="#f55485"/><circle cx="81" cy="33" r="7" fill="#ff97b2"/>',
 '<path stroke="currentColor" opacity=".55" stroke-width="3" stroke-linecap="round" d="M28 72h.1m5 4h.1m5-4h.1M82 72h.1m5 4h.1m5-4h.1"/>',
 '<path d="M25 51H95Q93 68 79 68Q66 68 63 55H57Q54 68 41 68Q27 68 25 51" fill="#212136"/><path stroke="#fff" opacity=".6" stroke-width="3" d="M35 60l6-6m33 6l6-6"/>'
]
let castSerial=0
function castArt(a){
 if(a.photo)return `<img alt="" src="${a.photo}" draggable="false">`
 const g='cast'+(++castSerial)
 const eye=(kind,x)=>`<g transform="translate(${x} 59)">${[
  '<ellipse rx="5.6" ry="8.3"/><circle cx="-1.7" cy="-3.6" r="1.85" fill="white"/>',
  '<circle r="7"/><circle cx="2" cy="-3" r="2" fill="white"/>',
  '<path d="M-6 2Q0-9 6 2" stroke="currentColor" stroke-width="4" stroke-linecap="round" fill="none"/>',
  '<path d="M-6 -4L5 0L-6 4" stroke="currentColor" stroke-width="3.6" stroke-linejoin="round" stroke-linecap="round" fill="none"/>',
  '<path d="M-6 1Q0 8 6 1" stroke="currentColor" stroke-width="3.6" stroke-linecap="round" fill="none"/>',
  '<path d="M0-10Q1-2 9 0Q1 2 0 10Q-1 2-9 0Q-1-2 0-10Z"/>',
  '<path d="M-7 -4L7 -1Q6 8 0 7Q-7 7-7 -4"/>',
  '<ellipse rx="9" ry="11" fill="white"/><ellipse rx="6" ry="8" cx="1"/><circle cy="-3" r="2" fill="white"/>'
 ][kind]}</g>`
 const pattern=['',`<rect width="120" height="120" fill="url(#${g}fade)"/>`,
  `<rect width="120" height="120" fill="url(#${g}dots)"/>`,`<rect width="120" height="120" fill="url(#${g}grid)"/>`,
  Array.from({length:14},(_,k)=>`<path fill="white" opacity=".28" transform="rotate(${k*360/14} 60 60)" d="M60 60L45 -40H69Z"/>`).join(''),
  '<path fill="white" d="M16 10q0 8 7 8-7 0-7 8 0-8-7-8 7 0 7-8M102 20q0 7 6 7-6 0-6 7 0-7-6-7 6 0 6-7M102 94l3 6 6 2-6 2-3 6-2-6-6-2 6-2Z"/>'][a.pattern]
 const garnish=({0:'<path d="M57 27Q62 9 71 8Q72 15 65 25Q82 20 91 30L71 32L76 42Q63 39 58 34Q48 42 38 41L46 32L30 30Q42 21 57 27" fill="#217750"/><path d="M58 31Q69 21 88 29Q74 27 58 31M58 31Q49 21 32 30Q48 30 58 31" fill="#76c84d"/>',
  2:'<circle cx="60" cy="62" r="30" fill="#ffea8b"/>',
  3:'<path d="M25 24L39 33L26 39ZM95 24L81 33L94 39Z" fill="#fff" opacity=".48"/>',
  6:'<path d="M30 14L37 35M90 14L83 35" stroke="#ffb5cd" stroke-width="8" stroke-linecap="round"/>',
  10:'<ellipse cx="60" cy="75" rx="20" ry="13" fill="#fff" opacity=".48"/>',
  11:'<path d="M19 62C-53 122 174 68 101 48C142 67 5 104 19 62" fill="#fff" opacity=".78"/>'})[a.shape]||''
 return `<svg aria-hidden="true" viewBox="0 0 120 120" xmlns="http://www.w3.org/2000/svg"><defs>
 <radialGradient id="${g}tone" cx=".35" cy=".2" r=".82"><stop stop-color="#fff" stop-opacity=".36"/><stop offset=".58" stop-color="#fff" stop-opacity="0"/><stop offset=".87" stop-color="#381448" stop-opacity=".07"/><stop offset="1" stop-color="#351040" stop-opacity=".24"/></radialGradient>
 <linearGradient id="${g}fade" x2=".6" y2="1"><stop stop-color="#fff" stop-opacity=".75"/><stop offset="1" stop-color="#fff" stop-opacity="0"/></linearGradient>
 <pattern id="${g}dots" width="13" height="13" patternUnits="userSpaceOnUse"><circle cx="5" cy="5" r="1.3" fill="white" opacity=".75"/></pattern>
 <pattern id="${g}grid" width="15" height="15" patternUnits="userSpaceOnUse"><path d="M0 15V0H15" opacity=".68" stroke="white" fill="none"/></pattern>
 </defs><rect width="120" height="120" fill="${a.bg}"/>${pattern}
 <ellipse cx="60" cy="105" rx="32" ry="4.3" fill="#332542" opacity=".09"/>
 <g class="castFigure"><path d="${castBodies[a.shape]}" fill="${a.color}"/><path d="${castBodies[a.shape]}" fill="url(#${g}tone)"/>${garnish}
 <g color="${a.ink}"><g fill="#f05968" opacity=".36"><ellipse cx="34" cy="71" rx="7.5" ry="4"/><ellipse cx="86" cy="71" rx="7.5" ry="4"/></g>
 <g fill="currentColor" class="castEyes">${eye(a.eyes===3?0:a.eyes,42)}${eye(a.eyes,78)}</g>
 <g fill="none" stroke="currentColor" stroke-linecap="round" stroke-width="3.3">${castMouths[a.mouth]}</g>${castExtras[a.extra]}</g></g></svg>`
}

Object.assign(shapes,{
 face:'M20 12a8 8 0 1 1-16 0 8 8 0 1 1 16 0M9 10v1m6-1v1m-6 3q3 3 6 0',
 random:'M3 5h3c6 0 6 14 12 14h3m-3-3 3 3-3 3M3 19h3q2 0 4-4m4-7q2-3 4-3h3m-3-3 3 3-3 3',
 photo:'M3 6q0-2 2-2h14q2 0 2 2v12q0 2-2 2H5q-2 0-2-2ZM3 17l5-5 4 4 3-3 6 6M16 9a1 1 0 1 1-2 0 1 1 0 1 1 2 0',
 reset:'M4 10A8.3 8.3 0 1 1 5 17M4 4v6h6'
})
function castList(){
 sheet('Personajes del equipo',`<p>${esc(projectName())} · Selecciona un perfil para cambiar su imagen.</p>
 <div id="castList">${members().map(([i])=>`<button type="button" onclick="editCharacter(${i},true)">${avatar(p.people[i])}<b>${nameOf(i)}</b><small>${esc(i===primary(p)?'Todos los proyectos':p.people[i].role)}</small></button>`).join('')}</div>`)
}
function editCharacter(i,fromList=false){
 if(!present(i))return
 const global=i===primary(p)
 const agent=p.people[i]
 characterEditor(agent.name,castFor(i),global?1:i,global,v=>{
  if(global)write(profileKey,{...JSON.parse(archiveRead(prefix+profileKey)||'{}'),appearance:v})
  else{agent.appearance=v;save()}
  view()
  if(fromList)castList()
  if(chart.open)paintChart()
 })
}
const characterDialog=document.createElement('dialog')
characterDialog.id='characterEditor'
characterDialog.setAttribute('aria-labelledby','characterTitle')
document.body.append(characterDialog)
function characterEditor(name,source,slot,global,saveCast,staged=false){
 const el=characterDialog,$c=sel=>el.querySelector(sel)
 const tabs={shape:'Forma',eyes:'Ojos',mouth:'Boca',extra:'Accesorios',color:'Colores',pattern:'Fondo',photo:'Foto'}
 let a={...source},page=a.photo?'photo':'shape',picture=null,upload=0,cropValues=[100,50,50]
 const undo=[],redo=[]
 function remember(){undo.push({...a});if(undo.length>40)undo.shift();redo.length=0}
 function change(values){
  remember()
  Object.assign(a,values)
  delete a.photo;picture=null
  render()
 }
 const btn=(act,body,style='')=>`<button type="button" data-do="${act}" class="${style}">${body}</button>`
 el.innerHTML=`<div class="castHead"><div class="grow"><h2 id="characterTitle">Editar personaje</h2><small>${esc(global?'Tommy Tomato · Todos los proyectos':projectName())}</small></div>
 <button type="button" data-do="undo" aria-label="Deshacer cambio" class="icon">${icon('reset')}</button>
 <button type="button" data-do="redo" aria-label="Rehacer cambio" class="icon">${icon('reset')}</button>
 <button type="button" data-do="close" aria-label="Cerrar editor" class="icon">${icon('close')}</button></div>
 <div class="castBody">
 <div class="castStage"><div id="castHero"></div><h3>${esc(name||'Nuevo agente')}</h3>
 <div class="castActions">${btn('random',icon('random',16)+'Aleatorio')+btn('default',icon('reset',16)+'Restablecer')}</div></div>
 <div class="castControls"><div id="castTabs"></div><div id="castOptions"></div></div></div>
 <div class="castFoot"><span id="castSample" aria-hidden="true"></span>
 <small class="grow">${staged?'Se aplicará al guardar el perfil.':global?'El cambio se verá en todos los proyectos.':'Solo en este proyecto.'}</small>
 ${btn('close','Cancelar')+btn('save',staged?'Usar imagen':'Guardar imagen','primary')}</div>`
 function palette(key,label,list){
  return `<div class="castLabel"><b>${label}</b><label class="picker"><span>${a[key].toUpperCase()}</span><input aria-label="Personalizar ${label.toLowerCase()}" type="color" data-color="${key}" value="${a[key]}"></label></div>
  <div class="swatches">${list.map(v=>`<button type="button" style="--swatch:${v}" data-tint="${key}" data-value="${v}" aria-label="${label} ${v}" aria-pressed="${a[key]===v}"></button>`).join('')}</div>`
 }
 function preview(){
  const show=castArt(a)
  $c('#castHero').innerHTML=show
  $c('#castSample').innerHTML=[36,25,17].map(n=>`<i class="avatar" style="width:${n}px;height:${n}px">${castArt(a)}</i>`).join('')
  $c('[data-do=undo]').disabled=!undo.length
  $c('[data-do=redo]').disabled=!redo.length
 }
 function render(){
  preview()
  $c('#castTabs').innerHTML=Object.entries(tabs).map(([k,label])=>`<button type="button" data-tab="${k}" aria-pressed="${page===k}">${k==='photo'?icon('photo',15):''}${label}</button>`).join('')
  let html=''
  if(page==='photo'){
   html=`<label class="castUpload">${icon('photo',26)}<strong>${a.photo?'Cambiar foto':'Subir foto'}</strong><small>JPG, PNG o WebP · Hasta 12 MB</small>
   <input type="file" id="castUpload" aria-label="Subir foto" accept="image/jpeg,image/png,image/webp"></label>
   <p role="alert" id="castProblem"></p>
   ${picture?['Zoom','Horizontal','Vertical'].map((v,n)=>`<label class="castRange">${v}<input type="range" min="${n?0:100}" max="${n?100:300}" value="${cropValues[n]}" id="crop${n}"></label>`).join(''):''}
   <small>Se guarda un recorte cuadrado en este Mac. La foto queda fuera de las consultas y las plantillas.</small>
   ${a.photo?btn('remove','Volver al personaje','inline'):''}`
  }else if(page==='color'){
   html=palette('color','Cuerpo',pigments)+palette('ink','Expresión',inkColors)
  }else{
   const list=cast[page]
   const tiles=list.map((label,j)=>{
    const sample={...a,[page]:j,photo:null}
    if(page==='eyes'&&a.extra===7)sample.extra=0
    return `<button type="button" data-part="${j}" aria-label="${label}" title="${label}" aria-pressed="${a[page]===j&&!a.photo}">
      ${castArt(sample)}<span>${label}</span></button>`
   }).join('')
   html=`<div class="castTiles ${page}">${tiles}</div>`
   if(page==='pattern')html+=palette('bg','Fondo',papers)
  }
  $c('#castOptions').innerHTML=html
 }
 function crop(){
  cropValues=[0,1,2].map(n=>+$c('#crop'+n).value)
  const canvas=document.createElement('canvas'),size=320
  canvas.width=canvas.height=size
  const g=canvas.getContext('2d')
  g.fillStyle=a.bg;g.fillRect(0,0,size,size)
  const w=picture.naturalWidth,h=picture.naturalHeight,area=Math.min(w,h)*100/+$c('#crop0').value
  g.drawImage(picture,(w-area)*+$c('#crop1').value/100,(h-area)*+$c('#crop2').value/100,area,area,0,0,size,size)
  a.photo=canvas.toDataURL('image/jpeg',.88)
  preview()
 }
 el.oninput=e=>{
  const key=e.target.dataset.color
  if(key){
   if(!e.target.dataset.changing){remember();e.target.dataset.changing='1'}
   a[key]=e.target.value;delete a.photo
   e.target.previousElementSibling.textContent=a[key].toUpperCase()
   preview()
  }else if(e.target.type==='range')crop()
 }
 el.onchange=async e=>{
  if(e.target.type==='color'){render();return}
  if(e.target.id!=='castUpload')return
  const file=e.target.files[0],problem=$c('#castProblem')
  if(!file)return
  if(!['image/jpeg','image/webp','image/png'].includes(file.type)||file.size>12*1024*1024){
   problem.textContent='Elige una imagen JPG, PNG o WebP de hasta 12 MB.';return
  }
  const url=URL.createObjectURL(file),order=++upload
  try{
   const img=new Image()
   img.src=url
   await img.decode()
   if(!el.open||!problem.isConnected||upload!==order)return
   if(img.naturalWidth*img.naturalHeight>50000000)throw Error()
   remember();picture=img;cropValues=[100,50,50];render();crop()
  }catch{problem.textContent='No se pudo leer la foto. Usa una imagen de hasta 50 megapíxeles.'}
  finally{URL.revokeObjectURL(url)}
 }
 el.onclick=e=>{
  const b=e.target.closest('button')
  if(!b)return
  const {tab,part,tint,value,do:action}=b.dataset
  if(tab){page=tab;render();return}
  if(part!=null){
   const update={[page]:+part}
   if(page==='eyes'&&a.extra===7)update.extra=0
   change(update);return
  }
  if(tint)return change({[tint]:value})
  if(action==='close'){el.close();return}
  if(action==='save'){saveCast(normalizeCast(a,slot));el.close();return}
  picture=null
  if(action==='undo'){redo.push({...a});a=undo.pop()}
  if(action==='redo'){undo.push({...a});a=redo.pop()}
  if(action==='default'){remember();a=castDefault(slot);page='shape'}
  if(action==='remove'){remember();delete a.photo;page='shape'}
  if(action==='random'){
   const pick=list=>Math.floor(Math.random()*list.length)
   remember();a=castDefault(slot)
   for(const [k,list] of Object.entries(cast))a[k]=pick(list)
   a.bg=papers[pick(papers)];a.color=pigments[pick(pigments)]
   if(page==='photo')page='shape'
  }
  render()
 }
 el.onclose=()=>{picture=null;el.innerHTML='';el.onclick=el.oninput=el.onchange=null}
 render();el.showModal()
}
