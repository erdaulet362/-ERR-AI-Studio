const el=k=>document.getElementById(k)
async function refresh(){
 const r=await fetch('/developer')
 if(!r.ok){el('info').textContent='Агент отключён на этом сервере';return}
 const {events,modules,models,static:restricted}=await r.json()
 if(!el('module').length){
  modules.forEach(x=>el('module').add(new Option(x,x)))
  el('model').add(new Option(restricted?'Хеш и синтаксис без исполнения':'Только тесты',''))
  if(models.length)el('model').add(new Option('FreeLLMAPI · первая разрешённая','@first'))
  models.forEach(x=>el('model').add(new Option(x,x)))
 }
 function parents(){
  el('parent').replaceChildren(new Option('Новая задача',''))
  events.filter(e=>e.state==='reviewed'&&e.details.module===el('module').value).forEach(e=>el('parent').add(new Option(e.task.slice(0,8)+' · '+e.details.model,e.task)))
 }
 el('module').onchange=parents;parents()
 el('journal').replaceChildren(...events.map(e=>{
  const a=document.createElement('details'),b=document.createElement('summary'),c=document.createElement('pre')
  a.className='panel';a.open=e.state==='reviewed'||e.state==='tests'
  b.textContent=e.task.slice(0,8)+' · '+e.state+' · '+new Date(e.ts*1000).toLocaleTimeString()
  c.textContent=e.details.suggestion||e.details.report||JSON.stringify(e.details,null,2)
  a.append(b,c);return a
 }))
 el('backup').onclick=()=>{
  const a=document.createElement('a')
  a.href=URL.createObjectURL(new Blob([JSON.stringify(events,null,2)],{type:'application/json'}))
  a.download='ERR-review.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),5000)
 }
 el('run').disabled=false
}
el('run').onclick=async()=>{
 el('run').disabled=true;el('info').textContent='Проверка…'
 try{
  const body=Object.fromEntries(['module','model','focus','parent'].map(k=>[k,el(k).value]))
  const r=await fetch('/developer',{method:'POST',headers:{'Content-Type':'application/json','x-studio':'1'},body:JSON.stringify(body)})
  const d=await r.json()
  el('info').textContent=r.ok?(d.passed===null?'Синтаксис проверен. Тесты не запускались':d.passed?'Тесты пройдены':'Есть ошибки'):'Ошибка '+r.status+' · '+d.detail
 }catch{el('info').textContent='Проверьте журнал'}
 finally{await refresh()}
}
refresh()
