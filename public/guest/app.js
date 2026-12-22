'use strict'
const $=id=>document.getElementById(id)
const stages=['Сценарий жасалуда','Бірінші кадр жасалуда','Екінші кадр жасалуда','Бірінші дыбыс жасалуда','Екінші дыбыс жасалуда','MP4 монтаждалуда','Видео дайын']
let running=false
async function api(path,data){
 const res=await fetch('/guest/api/'+path,{method:data===undefined?'GET':'POST',...(data===undefined?{}:{headers:{'x-studio':'1','Content-Type':'application/json'},body:JSON.stringify(data)})})
 const d=await res.json().catch(()=>({}))
 if(!res.ok)throw Error(typeof d.detail==='string'?d.detail:'HTTP '+res.status)
 return d
}
function show(state){
 $('progress').value=state.step||0
 $('status').textContent=state.enabled===false?'Қонақ режимі әзірге өшірулі.':state.step===6?'Видео дайын!':state.stage==='new'?('Бүгінгі ортақ бос орын: '+state.remaining):stages[state.step]||'Дайындық'
 $('start').disabled=running||state.enabled===false||state.stage!=='new'||state.remaining===0
 $('resume').hidden=state.enabled===false||state.stage==='new'||state.step===6||running
 $('download').hidden=state.step!==6
}
const msg=e=>({daily_demo_limit:'Бүгінгі тегін лимит аяқталды.',guest_disabled:'Қонақ режимі өшірулі.',quota:'Модельдің тегін лимиті аяқталды.',busy:'Сервер бос емес. Кейін жалғастырыңыз.',heavy_job_busy_or_stale_lock:'Сервер бос емес. Кейін жалғастырыңыз.',tts_unavailable:'Дауыс моделі қолжетімсіз.',approved_gemini_unavailable:'Мәтін моделі қолжетімсіз.'}[e.message]||'Өңдеу тоқтады. Кейін жалғастырып көріңіз.')
async function run(start){
 if(running)return
 running=true;$('start').disabled=true;$('resume').hidden=true
 let failure=''
 try{
  let state=start?await api('start',{idea:$('idea').value.trim(),lang:$('lang').value}):await api('status')
  show(state)
  while(state.step<6){
   if(state.enabled===false)throw Error('guest_disabled')
   state=await api('next',{});show(state)
   if(state.wait){
    $('status').textContent='Сурет лимитін күту: '+state.wait+' сек.'
    await new Promise(ok=>setTimeout(ok,state.wait*1000))
   }
  }
 }catch(e){failure=msg(e);$('status').textContent=failure;$('resume').hidden=false}
 finally{running=false;try{const state=await api('status');show(state);if(failure)$('status').textContent=failure}catch{}}
}
$('form').addEventListener('submit',e=>{e.preventDefault();run(true)})
$('resume').addEventListener('click',()=>run(false))
api('status').then(show).catch(()=>{$('status').textContent='Серверге қосылу мүмкін емес.';$('start').disabled=true})
