// El servicio Rust guarda los datos de las vistas web y macOS. El navegador
// conserva una copia compatible con las versiones previas y el modo sin servidor.
const linked=location.protocol==='http:'&&boot.length===64
const archivePrefix='sala-v1-'
function archiveRequest(method,path,body,retry=true){
 const xhr=new XMLHttpRequest()
 xhr.open(method,path,false)
 xhr.setRequestHeader('X-Sala',boot)
 if(path==='/session')xhr.setRequestHeader('X-Sala-Refresh','1')
 if(body)xhr.setRequestHeader('Content-Type','application/json')
 xhr.send(body?JSON.stringify(body):null)
 if(xhr.status===403&&retry){
  boot=archiveRequest('GET','/session',null,false).token
  return archiveRequest(method,path,body,false)
 }
 if(xhr.status===409)throw Error('Otra ventana modificó estos datos. Vuelve a abrir la vista para ver los últimos cambios.')
 if(xhr.status!==200)throw Error('No se pudo acceder al archivo local de Sala.')
 return JSON.parse(xhr.responseText)
}
function archiveOpen(){
 if(!linked)return null
 const db=archiveRequest('GET','/state')
 if(!Object.keys(db).length||!localStorage.getItem('sala-rust-imported')){
  const imported={}
  for(const key of Object.keys(localStorage)){
   if(!key.startsWith(archivePrefix))continue
   const short=key.slice(archivePrefix.length),value=localStorage.getItem(key)
   if(!/^[a-zA-Z0-9_:-]{1,120}$/.test(short))continue
   try{JSON.parse(value)}catch{continue}
   if(Object.hasOwn(db,short))continue
   imported[short]={old:null,value}
   db[short]=value
  }
  // Si la app ya se abrió en otra ventana, conservar también los proyectos
  // del navegador antiguo que todavía no figuran en el catálogo del Mac.
  if(db.list&&!imported.list){
   const previous=JSON.parse(localStorage.getItem(archivePrefix+'list')||'[]')
   const catalog=JSON.parse(db.list)
   const missing=previous.filter(c=>imported[c.key]&&!catalog.some(row=>row.key===c.key))
   if(missing.length){
    const value=JSON.stringify([...catalog,...missing])
    imported.list={old:db.list,value};db.list=value
   }
  }
  if(Object.keys(imported).length)archiveRequest('PUT','/state',imported)
  try{localStorage.setItem('sala-rust-imported','1')}catch{}
 }
 return db
}
// Al volver a una vista, respetar cualquier formulario que siga abierto.
if(linked)window.addEventListener('focus',async()=>{
 if(!id||running||document.querySelector('dialog[open]'))return
 try{
  const latest=await request('/state')
  if(running||document.querySelector('dialog[open]'))return
  if(Object.keys(latest).some(k=>k!=='last'&&archive[k]!==latest[k]))location.reload()
 }catch{}
})
const archive=archiveOpen()
const archiveRead=key=>linked?archive[key.slice(archivePrefix.length)]??null:localStorage.getItem(key)
function archiveWrite(key,value){
 if(linked){
  const old=archive[key]??null
  if(old!==value){
   archiveRequest('PUT','/state',{[key]:{old,value}})
   archive[key]=value
  }
 }
 try{localStorage.setItem(archivePrefix+key,value)}catch(err){if(!linked)throw err}
}
