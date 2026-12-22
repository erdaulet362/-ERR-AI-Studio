// Project-specific production information, kept in IndexedDB with the timeline.
function plan(){
 const sorted=projects.filter(v=>v.datePlan).sort((a,b)=>a.datePlan.localeCompare(b.datePlan))
 return '<div class="panel"><h3>'+t('План публикаций','Жариялау жоспары')+'</h3>'+
 (sorted.map(q=>btn('open:'+q.id,esc(q.datePlan.replace('T',' '))+' · '+esc(q.title||formats()[q.kind]),'chip')).join('')||'<p>'+t('Укажите дату в карточке проекта. Публикация вручную.','Жобаға күнді белгілеңіз. Қолмен жарияланады.')+'</p>')+'</div>'
}
function production(){
 return '<details class="panel"><summary>'+t('Серия, права и публикация','Серия, құқықтар және жариялау')+'</summary>'+
 field(t('Персонажи, внешность и сюжет','Кейіпкерлер, келбеті және сюжет'),'story',p.story,t('Сезон, серия, герои и характеры','Маусым, серия, кейіпкерлер мен мінездері'),500)+
 btn('duplicate',i('copy')+t('Новая серия с теми же героями','Сол кейіпкерлермен жаңа серия'),'chip')+
 field(t('Источники и лицензии','Дереккөздер мен лицензиялар'),'rights',p.rights,t('Автор, ссылка, разрешение на монетизацию','Автор, сілтеме, монетизацияға рұқсат'))+
 '<label>'+t('Дата публикации по местному времени','Жергілікті уақыт бойынша жариялау')+'<input type="datetime-local" data-key="datePlan" value="'+esc(p.datePlan)+'"></label><p>'+t('Проверьте права на каждый материал, субтитры и синхронизацию. Публикация вручную.','Әр материалдың құқығын, субтитр мен дыбыс сәйкестігін тексеріңіз. Қолмен жарияланады.')+'</p>'+
 btn('backup',i('download')+t('Резервная копия','Сақтық көшірме'),'chip')+'</details>'
}
function modes(){
 return '<select data-key="mode">'+['script','hook','ideas','director','meta','translate'].map((a,k)=>'<option value="'+a+'" '+(a===p.mode?'selected':'')+'>'+[t('Сценарий','Сценарий'),t('Вступления','Кіріспелер'),t('Идеи','Идеялар'),t('Режиссёрский план','Режиссерлік жоспар'),t('Названия, описание, хэштеги','Атаулар, сипаттама, хэштегтер'),t('Перевод','Аударма')][k]+'</option>').join('')+(cap.roles||[]).map(name=>'<option '+(name===p.mode?'selected':'')+' value="'+esc(name)+'">ERR '+esc(name)+'</option>').join('')+'</select>'
}
function searchPanel(){
 return '<details class="panel"><summary>'+t('Поиск источников на GitHub','GitHub дереккөздерін іздеу')+'</summary><p>'+t('Поисковая фраза будет отправлена в GitHub. Не указывайте личные данные.','Сұрау GitHub-қа жіберіледі. Жеке деректерді енгізбеңіз.')+'</p><input id="query" maxlength="100" placeholder="Kazakh TTS">'+btn('search',t('Найти','Іздеу'),'chip')+'<div id="links"></div></details>'
}
async function search(){
 let query=$('#query').value.trim(), links=$('#links')
 if(!query)return toast(missing())
 links.innerHTML='<progress></progress>'
 try{
  let items
  try{
  const r=await fetch('/research',{method:'POST',headers:{'x-studio':'1','Content-Type':'application/json'},body:JSON.stringify({query})})
  if(!r.ok)throw Error()
  items=await r.json()
  }catch{
   const r=await fetch('https://api.github.com/search/repositories?'+new URLSearchParams({q:query,per_page:5}),{credentials:'omit',referrerPolicy:'no-referrer'})
   if(!r.ok)throw Error()
   items=(await r.json()).items.map(v=>({url:v.html_url,title:v.full_name,text:v.description||''}))
  }
  links.innerHTML=items.filter(v=>v.url?.startsWith('https://github.com/')).map(v=>'<p><a target="_blank" rel="noreferrer" href="'+esc(v.url)+'">'+esc(v.title)+' ↗</a><br>'+esc(v.text)+'</p>').join('')||t('Нет результатов','Нәтиже жоқ')
 }catch{links.innerHTML=t('Поиск недоступен','Іздеу қолжетімсіз')+' · <a rel="noreferrer" target="_blank" href="https://github.com/search?type=repositories&q='+encodeURIComponent(query)+'">GitHub ↗</a>'}
}
// A length-prefixed JSON header, then raw blobs. No base64 copies of large videos.
function backup(){
 let blobs=[]
 function pack(k,v){
  if(!(v instanceof Blob))return v
  blobs.push(v)
  return {blob:blobs.length-1,size:v.size,type:v.type,name:v.name||'media'}
 }
 const head=new TextEncoder().encode(JSON.stringify(p,pack))
 const meta=new DataView(new ArrayBuffer(8));meta.setUint32(0,0x45525231);meta.setUint32(4,head.length)
 const file=new Blob([meta,head,...blobs],{type:'application/octet-stream'})
 modal(t('Резервная копия','Сақтық көшірме'),dl(file,'studio-'+p.id+'.err'))
}
async function restore(file){
 try{
  const head=new DataView(await file.slice(0,8).arrayBuffer())
  let start=8+head.getUint32(4)
  if(head.getUint32(0)!==0x45525231||start>200000)throw Error()
  const raw=JSON.parse(await file.slice(8,start).text())
  const q={id:Date.now(),date:Date.now(),scenes:[]}
  if(![0,1,2].includes(raw.kind)||!['9:16','16:9'].includes(raw.ratio)||raw.scenes.length>12)throw Error()
  for(let k of ['kind','title','idea','speech','script','speaker','lang','ratio','mode','datePlan','story','rights','prompt','effect','draft','fps','quality','mbps','effects','musicGain','dialogue','resolution','v11Voice'])
   if(['string','number'].includes(typeof raw[k]))q[k]=raw[k]
  const blobs=[]
  for(const desc of [...raw.scenes.flatMap(s=>[s.file,s.pipeVoice]),raw.audio,raw.music,raw.pipelineOutput].filter(Boolean).sort((a,b)=>a.blob-b.blob)){
   if(desc.blob!==blobs.length||!Number.isSafeInteger(desc.size)||desc.size<1||!(/^(audio|video|image)\/[\w.+-]+$/.test(desc.type)))throw Error()
   blobs.push(new File([file.slice(start,start+desc.size)],'restored-'+String(desc.name).replace(/[^a-zA-Z0-9._-]/g,''),{type:desc.type}))
   start+=desc.size
  }
  if(start!==file.size)throw Error()
  for(const s of raw.scenes){
   if(!blobs[s.file.blob])throw Error()
   q.scenes.push({file:blobs[s.file.blob],video:!!s.video,zoom:!!s.zoom,start:+s.start||0,speed:+s.speed||1,sec:+s.sec||5,focus:+(s.focus??50),caption:String(s.caption||''),cues:Array.isArray(s.cues)?s.cues.slice(0,40):undefined,autoIndex:Number.isInteger(s.autoIndex)?s.autoIndex:undefined,pipeKey:typeof s.pipeKey==='string'?s.pipeKey:undefined,pipeVoice:s.pipeVoice?blobs[s.pipeVoice.blob]:undefined})
  }
  if(Array.isArray(raw.autoPlan)&&raw.autoPlan.length<=12)q.autoPlan=raw.autoPlan.map(s=>({visual:String(s.visual||'').slice(0,950),narration:String(s.narration||'').slice(0,1000),sec:Math.min(120,Math.max(1,Number(s.sec)||5))}));
  if(raw.pipeline&&typeof raw.pipeline.key==='string')q.pipeline={id:String(raw.pipeline.id||''),key:raw.pipeline.key,stage:String(raw.pipeline.stage||''),voice:String(raw.pipeline.voice||'Kore'),nextImageAt:Number(raw.pipeline.nextImageAt)||0,error:String(raw.pipeline.error||'').slice(0,180)}
  for(const k of ['audio','music','pipelineOutput'])if(raw[k])q[k]=blobs[raw[k].blob]
  await store('put',q);change('projects');toast(saved())
 }catch{toast(t('Ошибка восстановления','Қалпына келтіру қатесі'))}
}
function soundOptions(){
 return '<label>'+t('Звук смены сцен','Кадр ауысу дыбысы')+' · Lemo<select data-key="effect">'+['','pop','ding'].map(x=>'<option value="'+x+'" '+(x===p.effect?'selected':'')+'>'+(x||t('Без эффекта','Әсерсіз'))+'</option>').join('')+'</select></label>'
}
function checks(){
 if(!p.scenes.length)return ''
 const messages=[]
 if(p.script&&projects.some(q=>q.id!==p.id&&q.script&&overlap(p.script,q.script)>=.6))
  messages.push(tr('Похожие фразы в другом проекте. Проверьте текст.','Басқа жобада ұқсас сөйлемдер бар. Мәтінді тексеріңіз.','Similar phrases in another project. Review the script.'))
 if(new Set(p.scenes.map(s=>s.file)).size<p.scenes.length)
  messages.push(tr('Один файл использован несколько раз','Файл бірнеше рет қолданылған','A file is reused'))
 const secs=p.scenes.reduce((a,s)=>a+Number(s.sec),0)
 const bytes=[...p.scenes.map(s=>s.file),p.music,p.audio].reduce((a,f)=>a+(f?.size||0),0)
 if(p.scenes.some(s=>s.sec<1||s.sec>120||!Number.isInteger(s.sec))||secs>300||bytes>95000000)
 messages.push(en?'Check media limits':t('Проверьте лимиты монтажа','Монтаж шектеулерін тексеріңіз'))
 if(p.scenes.some(s=>!s.caption.trim()&&!s.cues?.length))messages.push(en?'Some scenes have no subtitles':t('Есть сцены без субтитров','Субтитрсіз кадрлар бар'))
 if(p.scenes.some(s=>s.caption.length>s.sec*19))messages.push(en?'Subtitles may be too fast':t('Субтитры могут читаться слишком быстро','Субтитр тым жылдам болуы мүмкін'))
 if(!p.rights?.trim())messages.push(en?'Licenses not recorded':t('Лицензии не указаны','Лицензиялар көрсетілмеген'))
 return '<p id="quality">'+(bytes/1e6).toFixed(1)+' MB · '+secs+' s'+(messages.length?'<br>'+messages.join('<br>'):'')+'</p>'
}
function autoCaptions(){
 const text=(p.speech||p.script||'').trim()
 if(!text||!p.scenes.length)return toast(missing())
 const words=text.split(/\s+/)
 const chunks=p.scenes.map((s,k)=>{
  let n=Math.ceil(words.length/(p.scenes.length-k))
  return words.splice(0,n).join(' ')
 })
 if(chunks.some(c=>c.length>120))return toast(en?'Use fewer words or more scenes':t('Сократите текст или добавьте сцены','Мәтінді қысқартыңыз немесе кадр қосыңыз'))
 if(p.scenes.some(s=>s.caption)&&!confirm(en?'Replace current subtitles?':t('Заменить субтитры?','Субтитрлер ауыстырылсын ба?')))return
 p.scenes.forEach((s,k)=>{s.caption=chunks[k];delete s.cues});refresh()
}
async function shareClip(){
 try{await navigator.share({files:[new File([result],'ERR.mp4',{type:'video/mp4'})]})}
 catch(e){if(e.name!=='AbortError')toast(t('Скачать','Жүктеп алу')+' MP4')}
}
function shareButton(){
 return navigator.canShare?.({files:[new File([],'ERR.mp4',{type:'video/mp4'})]})?btn('share',en?'Share':t('Поделиться','Бөлісу'),'chip'):''
}

