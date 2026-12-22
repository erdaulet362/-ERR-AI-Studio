// WebKit private sessions can refuse blobs in IndexedDB. Use a separate,
// immutable ArrayBuffer record per asset, only write new assets on save.
let writeChain=Promise.resolve()
const assetIds=new WeakMap()
function store(action='put',obj=p){
 const snapshot=action==='put'?{...obj,pipeline:obj.pipeline?{...obj.pipeline}:undefined,scenes:obj.scenes.map(s=>({...s}))}:obj
 const job=writeChain.then(()=>commit(action,snapshot))
 writeChain=job.catch(()=>{})
 return job
}
async function commit(action,obj){
 if(!db)throw Error(error())
 const pending=new Map()
 async function pack(holder,key){
  const file=holder[key]
  if(!file)return
  let id=assetIds.get(file)
  if(!id){
   id=crypto.randomUUID()
   pending.set(id,{data:await file.arrayBuffer(),file})
  }
  holder[key]={ref:id,type:file.type,name:file.name||'media'}
 }
 if(action==='put'){
  for(const s of obj.scenes){await pack(s,'file');await pack(s,'pipeVoice')}
  await pack(obj,'audio');await pack(obj,'music');await pack(obj,'pipelineOutput')
 }
 return new Promise((ok,no)=>{
 const tx=db.transaction(['projects','assets'],'readwrite')
 const s=tx.objectStore('projects'),assets=tx.objectStore('assets')
 for(const [id,{data}] of pending)assets.put(data,id)
 if(action!=='getAll')s[action](obj)
 const all=s.getAll()
 all.onsuccess=()=>{
  const live=new Set()
  for(const q of all.result)for(const a of [q.audio,q.music,q.pipelineOutput,...q.scenes.flatMap(v=>[v.file,v.pipeVoice])])if(a?.ref)live.add(a.ref)
  const keys=assets.getAllKeys()
  keys.onsuccess=()=>{for(const id of keys.result)if(!live.has(id))assets.delete(id)}
 }
 tx.oncomplete=()=>{
  for(const [id,{file}] of pending)assetIds.set(file,id)
  projects=all.result.sort((a,b)=>b.date-a.date);ok()
 }
 tx.onabort=()=>no(Error(error()))
 })
}
async function loadProject(id){
 await writeChain
 const record=projects.find(q=>q.id===id)
 const q={...record,scenes:record.scenes.map(s=>({...s}))}
 const tx=db.transaction('assets'),assets=tx.objectStore('assets')
 function unpack(holder,k){
  const a=holder[k]
  if(!a?.ref)return
  const req=assets.get(a.ref)
  req.onsuccess=()=>{
   if(!req.result){tx.abort();return}
   const file=new File([req.result],a.name,{type:a.type})
   assetIds.set(file,a.ref)
   holder[k]=file
  }
 }
 for(const s of q.scenes){unpack(s,'file');unpack(s,'pipeVoice')}
 unpack(q,'audio');unpack(q,'music');unpack(q,'pipelineOutput')
 return new Promise((ok,no)=>{tx.oncomplete=()=>ok(q);tx.onabort=()=>no(Error(error()))})
}

