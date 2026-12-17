const tr=(ru,kz,eng)=>en?eng:t(ru,kz)
function catalog(){
 const msg={
 url:tr('Укажите FREELLMAPI_URL с HTTPS и /v1','FREELLMAPI_URL мекенжайын тексеріңіз','Check FREELLMAPI_URL'),
 key:tr('На сервере нет FREELLMAPI_KEY','Серверде FREELLMAPI_KEY жоқ','FREELLMAPI_KEY missing'),
 invalid_key:tr('401 · Проверьте единый ключ','401 · Бірыңғай кілтті тексеріңіз','401 · Check unified key'),
 denied:'403 · FreeLLMAPI', route:'404 · /v1/models', quota:'429 · FreeLLMAPI',
 allowlist:tr('Заполните FREE_MODELS на сервере','Серверде FREE_MODELS толтырыңыз','Set FREE_MODELS on server'),
 no_match:tr('Доступные ID не совпали с FREE_MODELS','ID тізімі FREE_MODELS мәніне сәйкес емес','Check FREE_MODELS against enabled IDs'),
 no_provider:tr('Включите модель и ключ провайдера в FreeLLMAPI','FreeLLMAPI ішінде модель мен провайдер кілтін қосыңыз','Enable a provider key and a model in FreeLLMAPI'),
 catalog:tr('Некорректный каталог','Тізім қатесі','Invalid catalog')
 }
 if(cap.remote===undefined)return '<h3>FreeLLMAPI</h3><progress></progress>'+btn('sync',tr('Обновить модели','Тізімді жаңарту','Refresh models'),'chip')
 const note=cap.reason?(msg[cap.reason]||tr('Сбой запроса','Сұрау қатесі','Request failed')+' · '+esc(cap.reason)):''
 let html='<h3>FreeLLMAPI · '+state(cap.remote)+'</h3><p>'+note+'</p>'
 if(cap.remote)html+='<p>'+tr('Найдено в каталоге','Тізімде','Discovered')+' · '+cap.discovered+'<br>'+tr('Разрешено на сервере','Серверде рұқсат етілген','Allowlist size')+' · '+cap.configured+'</p>'
 if(cap.catalog?.length)html+='<details><summary>'+tr('ID моделей чата · тариф нужно проверить','Чат модельдерінің ID · тарифті тексеріңіз','Chat model IDs · verify rates')+'</summary><p style="overflow-wrap:anywhere">'+cap.catalog.map(esc).join('<br>')+'</p></details>'
 if(cap.models?.slice(1).some(x=>x.length))html+='<p>'+tr('Модели изображений и речи указаны вручную. Доступ проверяется при запросе.','Сурет пен дыбыс модельдері қолмен енгізілген. Қолжетімділік сұрау кезінде тексеріледі.','Media models are configured manually. Access is checked on request.')+'</p>'
 html+=btn('sync',tr('Обновить модели','Тізімді жаңарту','Refresh models'),'chip')
 html+='<p>'+tr('Выбор внешней модели отправляет ей текст. Тариф проверяется у провайдера.','Сыртқы модельге мәтін жіберіледі. Тарифті провайдерден тексеріңіз.','Selected external models receive your text. Verify pricing at the provider.')+'</p>'
 for(let k=0;k<3;k++){
 const list=cap.models?.[k]||[]
 const local=[cap.local?'Qwen3 1.7B':'', '',cap.piper?'Piper · ISSAI':''][k]
 html+='<label>'+sections()[k]+'<select data-model="'+k+'" '+(!list.length?'disabled':'')+'><option value="">'+(local||state(false))+'</option>'+(k===0&&list.length?'<option value="@first" '+(localStorage.model0==='@first'?'selected':'')+'>'+tr('Авто · первая разрешённая','Авто · рұқсат етілген бірінші модель','Auto · first approved')+'</option>':'')+list.map(id=>'<option '+(id===localStorage['model'+k]?'selected':'')+' value="'+esc(id)+'">'+esc(id)+'</option>').join('')+'</select></label>'
 }
 if(cap.models?.[2]?.length)html+='<label>Voice ID<input data-model="3" value="'+esc(model(3))+'"></label>'
 if(cap.fallbacks?.length)html+='<small>FREE_CHAT_FALLBACKS · '+esc(cap.fallbacks.join(' → '))+'</small>'
 if(cap.developer)html+='<br><a class="chip" href="/developer.html">Developer Agent ↗</a>'
 return html
}
function entry(){
 return '<section class="movie"><img alt="" src="/ERR-Star-2.jpg"><div><small>ERR Originals · 9:16</small><h3>Көлдегі жұлдыз</h3><a href="/star2.html">'+tr('Смотреть','Көру','Watch')+' · 37 s ↗</a></div>'+btn('cartoon',i('clapperboard')+tr('Студия','Студия','Studio'),'chip')+'</section>'
}
let template, poll
const post=(path,body)=>fetch(path,{method:'POST',headers:{'x-studio':'1','content-type':'application/json'},body:JSON.stringify(body||{})})
function film(){
 if(!template)return '<progress></progress>'
 return '<div class="narrow"><div class="row">'+btn('home',i('arrow-left'))+'<h3>'+tr('Мультстудия','Мультстудия','Animation studio')+'</h3>'+btn('jobs',i('folder-clock'),'chip','Queue')+'</div><div class="panel"><p>'+tr('Два героя у озера. Действия заданы сценой. Измените казахские реплики и голоса. При наличии ONNX используются метки фонем, иначе громкость.','Көлдегі екі кейіпкер. Қимыл алдын ала белгіленген. Қазақша сөздері мен дауыстарын өзгертіңіз. ONNX болса ауыз қимылы фонемаларға, болмаса дауыс деңгейіне байланысты.','Two characters by a lake. Fixed choreography. Edit Kazakh lines and voices. Phoneme timing with ONNX, otherwise amplitude.')+'</p><input maxlength="22" id="filmTitle" value="'+esc(template.title)+'">'+template.names.map((name,k)=>'<label>'+esc(name)+' · Piper<select class="cast">'+Array.from({length:6},(_,i)=>'<option value="'+i+'" '+(template.voices[k]===i?'selected':'')+'>ISSAI '+(i+1)+'</option>').join('')+'</select></label>'+btn('listen:'+k,i('play')+tr('Послушать','Тыңдау','Listen'),'chip')).join('')+'<div id="audition"></div><label>'+tr('Темп речи','Сөйлеу қарқыны','Speed')+'<input id="tempo" type="number" step=".05" min=".8" max="1.2" value="'+(template.speed||1)+'"></label><details><summary>'+tr('Реплики','Диалог','Dialogue')+' · '+template.lines.length+'</summary>'+template.lines.map(([w,line],k)=>'<label>'+(k+1)+' · '+esc(template.names[w])+'<textarea class="line" maxlength="74">'+esc(line)+'</textarea></label>').join('')+'</details><br>'+(cap.animation===false?'<p>'+tr('Рендер на сервере недоступен. Нужны Piper, голос ISSAI, шрифт и FFmpeg.','Серверде рендер қолжетімсіз. Piper, ISSAI, қаріп және FFmpeg қажет.','Server needs Piper, ISSAI voice, font and FFmpeg.')+'</p>':btn('submitfilm',i('play')+tr('В очередь','Кезекке қосу','Queue render'),'primary'))+'<p>1080 × 1920 · 24 fps · Piper · FFmpeg</p></div><div id="queue"></div></div>'
}
function capture(){
 if(!$('#filmTitle'))return
 template.title=$('#filmTitle').value
 template.speed=Number($('#tempo').value)
 template.voices=Array.from(document.querySelectorAll('.cast'),s=>Number(s.value))
 document.querySelectorAll('.line').forEach((v,k)=>template.lines[k][1]=v.value)
 localStorage.film=JSON.stringify(template)
}
document.addEventListener('input',()=>{if(page==='film')capture()})
const statusNames=()=>({
 running:tr('В работе','Жасалуда','Running'),queued:tr('В очереди','Кезекте','Queued'),done:tr('Готово','Дайын','Ready'),
 failed:tr('Ошибка рендера','Қате','Failed'),cancelled:tr('Отменено','Тоқтатылды','Cancelled'),
 paused:tr('Пауза','Кідіріс','Paused'),held:tr('Пауза','Кідіріс','Paused')})
let records=[]
async function queue(){
 clearTimeout(poll)
 if(!$('#queue'))return
 try{
 const r=await fetch('/jobs')
 records=await r.json()
 if(!$('#queue'))return
 const states=statusNames()
 $('#queue').innerHTML='<h2>'+tr('Очередь','Кезек','Queue')+'</h2>'+records.map(j=>{
 const k=j.id,live=['running','queued','paused','held'].includes(j.state)
 return '<div class="panel"><b>'+esc(j.spec.title)+'</b><small>'+states[j.state]+' · '+new Date(j.created*1000).toLocaleString()+'</small>'+
 (live?'<p>'+(j.stage==='speech'?sections()[2]:j.stage==='check'?tr('Проверка','Тексеру','Checking'):tr('Кадры','Кадрлар','Frames'))+' · '+j.progress+' / '+j.total+'</p>':'')+
 (live?btn('ctrl:'+(j.state==='held'||j.state==='paused'?'resume':'pause')+':'+k,j.state==='held'||j.state==='paused'?tr('Продолжить','Жалғастыру','Resume'):tr('Пауза','Кідіріс','Pause'),'chip')+btn('ctrl:cancel:'+k,tr('Отменить','Тоқтату','Cancel'),'chip'):'')+
 (j.state==='failed'?btn('ctrl:resume:'+k,tr('Повторить','Қайталау','Retry'),'chip'):'')+
 (j.state==='done'?'<video preload="none" poster="/jobs/'+k+'/cover.jpg" playsinline controls src="/jobs/'+k+'/story.mp4"></video>'+['story.mp4','story.srt','story.vtt','cover.jpg'].map(f=>'<a class="chip" download href="/jobs/'+k+'/'+f+'">'+f.split('.')[1].toUpperCase()+'</a>').join(''):'')+
 btn('editfilm:'+k,i('copy')+tr('Новая версия','Жаңа нұсқа','New version'),'chip')+'</div>'}).join('')+
 (records.some(j=>['queued','paused','running','held'].includes(j.state))?btn('halt',tr('Остановить очередь','Кезекті тоқтату','Stop queue'),'chip'):'')
 if(records.some(j=>['running','queued'].includes(j.state)))poll=setTimeout(()=>{if($('#queue video:not([paused])')&&Array.from(document.querySelectorAll('#queue video')).some(v=>!v.paused)){poll=setTimeout(queueWhenIdle,1500)}else queue()},2000)
 }catch{toast(state(false))}
}
function queueWhenIdle(){if(Array.from(document.querySelectorAll('#queue video')).some(v=>!v.paused))poll=setTimeout(queueWhenIdle,1500);else queue()}
async function studioAction(action,button){
 const [a,id,key]=action.split(':')
 try{
 if(a==='listen'){
  capture()
  const line=template.lines.find(x=>x[0]===Number(id))
  button.disabled=true
  const r=await post('/api/speech',{speaker:template.voices[id],speed:template.speed,text:line[1]})
  if(!r.ok)throw Error()
  const audio=new Audio(link(await r.blob()))
  audio.controls=true;$('#audition').replaceChildren(audio);await audio.play().catch(()=>{});return
 }
 if(a==='sync'){
 button.disabled=true
 cap=await fetch('/api/status?refresh=true').then(r=>r.json())
 if(page==='settings')draw()
 return
 }
 if(a==='cartoon'||a==='editfilm'){
 template=a==='cartoon'?(localStorage.film?JSON.parse(localStorage.film):await fetch('/jobs/template').then(r=>r.json())):JSON.parse(JSON.stringify(records.find(j=>j.id===id).spec))
 change('film');await queue();return
 }
 if(a==='jobs')return $('#queue').scrollIntoView()
 if(a==='halt'&&!confirm(button.innerText+'?'))return
 if(a==='submitfilm')capture()
 button.disabled=true
 const r=await post(a==='submitfilm'?'/jobs':a==='halt'?'/jobs/stop':'/jobs/'+key+'/'+id,a==='submitfilm'?template:null)
 if(!r.ok)toast(r.status===422?tr('Проверьте длину реплик и темп','Мәтін мен қарқынды тексеріңіз','Check dialogue and speed'):r.status===429?tr('Очередь заполнена','Кезек толы','Queue full'):state(false)+' · '+r.status)
 await queue()
 if(a==='submitfilm')$('#queue')?.scrollIntoView()
 }catch{toast(state(false))}finally{button.disabled=false}
}
const opts=(values,current)=>values.map(x=>'<option '+(Number(current)===x?'selected':'')+'>'+x+'</option>').join('')
function speedControl(s,k){return '<label>×<select data-sc="'+k+'" data-prop="speed">'+opts([.5,.75,1,1.25,1.5,2],s.speed||1)+'</select></label>'}
function estimate(){return 'MP4 · '+tr('ориентир по битрейту','битрейт бойынша болжам','bitrate estimate')+' ≈ '+(p.scenes.reduce((a,s)=>a+Number(s.sec),0)*(Number(p.mbps||8)+.16)/8).toFixed(1)+' MB'}
function editSettings(){
 return '<details><summary>MP4 · FPS · '+tr('Звук','Дыбыс','Audio')+'</summary>'+
 [['fps','FPS',[24,25,30,60],24],['quality','CRF · 18 ↑',[18,21,26],21],['mbps','Mbps',[3,5,8,12,20,35],8]].map(([key,label,values,start])=>'<label>'+label+'<select data-key="'+key+'">'+opts(values,p[key]||start)+'</select></label>').join('')+
 '<p id="estimate">'+estimate()+'</p>'+[['dialogue',sections()[2],1],['musicGain',tr('Музыка','Музыка','Music'),.18],['effects','FX',1]].map(([key,label,def])=>'<label>'+label+'<input type="range" min="0" max="1" step=".01" data-key="'+key+'" value="'+Number(p[key]??def)+'"></label>').join('')+'</details>'
}
