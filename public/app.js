const $=s=>document.querySelector(s), main=$('main'),dialog=$('dialog')
let en=localStorage.lang==='en',kk=localStorage.lang==='kk', page='home', cap={}, projects=[], p, tab, db, busy=false, timer, urls=[], result
const t=(r,k)=>en?(english[r]||r):kk?k:r, esc=s=>String(s??'').replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;')
const i=n=>'<svg viewBox="0 0 24 24" aria-hidden="true">'+icons[n]+'</svg>'
const btn=(a,s,c='',label='')=>'<button class="'+c+'" data-do="'+a+'" '+(label?'aria-label="'+label+'"':'')+'>'+s+'</button>'
const formats=()=>[t('Мультфильм','Мультфильм'),t('YouTube-видео','YouTube видео'),'Shorts & TikTok']
const sections=()=>[t('Сценарий','Сценарий'),t('Изображения','Суреттер'),t('Озвучка','Дыбыстау'),t('Монтаж','Монтаж')]
const names=['file-text','image','mic','scissors']
const sub=()=>[t('Генерация текста','Мәтін құру'),t('AI-генерация','AI арқылы жасау'),t('На казахском','Қазақ тілінде'),t('Субтитры и MP4','Субтитр және MP4')]
const fresh=()=>t('Новый проект','Жаңа жоба')
const goBtn=()=>btn('new',i('plus')+fresh(),'primary')
function toast(msg){let node=$('#toast');node.textContent=msg;node.classList.add('show');clearTimeout(timer);timer=setTimeout(()=>node.classList.remove('show'),4300)}
function header(){
 document.documentElement.lang=en?'en':kk?'kk':'ru'
 $('header').innerHTML='<div class="wrap">'+btn('home','<img src="/logo.svg" alt="">ERR AI Studio','brand')+'<nav>'+['home','projects','settings'].map((a,x)=>btn(a,i(['house','folder-open','settings'][x])+[t('Главная','Басты бет'),t('Проекты','Жобалар'),t('Настройки','Баптаулар')][x],(page===a||page==='edit'&&x===1)?'active':'')).join('')+'</nav><div class="right">'+btn('lang',i('globe')+(en?'EN':kk?'ҚАЗ':'RU')+i('chevron-down'),'lang')+btn('settings','ER','avatar',t('Профиль','Профиль'))+'</div></div>'
}
const cards=()=>'<div class="cards">'+formats().map((s,x)=>btn('format:'+x,'<img src="/card'+x+'.webp" alt=""><span>'+s+'</span>'+i('arrow-up-right'),'card')).join('')+'</div>'
function home(){
 return '<section class="hero"><span class="eyebrow">ERR CREATIVE ENGINE</span><h1>'+t('Что создадим','Бүгін не')+'<br><strong>'+t('сегодня?','жасаймыз?')+'</strong></h1><p class="hero-copy">AI сценарий → раскадровка → дауыс → MP4</p>'+goBtn()+'</section><h2>'+t('Создать видео','Видео жасау')+'</h2>'+cards()+'<h2>'+t('AI-инструменты','AI құралдары')+'</h2><div class="tools">'+sections().map((s,x)=>btn('tool:'+x,'<b>'+i(names[x])+'</b><span>'+s+'<small>'+sub()[x]+'</small></span>'+i('chevron-right'),'tool')).join('')+'</div>'+entry()+(projects.length?'<h2>'+t('Последние проекты','Соңғы жобалар')+'</h2>'+listing(3):'')
}
function listing(n){
 return projects.slice(0,n).map(q=>'<div class="item">'+btn('open:'+q.id,'<img src="/card'+q.kind+'.webp" alt=""><span>'+esc(q.title||formats()[q.kind])+'<small>'+q.ratio+' · '+new Date(q.date).toLocaleString(en?'en-US':kk?'kk-KZ':'ru-RU')+'</small></span>','grow')+btn('remove:'+q.id,i('trash-2'),'',t('Удалить','Жою'))+'</div>').join('')||'<div class="panel empty">'+i('folder-open')+'<h3>'+t('Проектов пока нет','Әзірге жоба жоқ')+'</h3>'+goBtn()+'</div>'
}
function draw(){
 urls.forEach(URL.revokeObjectURL);urls=[]
 header()
 main.innerHTML=page==='film'?film():page==='home'?home():page==='projects'?'<div class="row"><h2>'+t('Мои проекты','Менің жобаларым')+'</h2>'+goBtn()+'</div><p>'+t('Сохранены в этом браузере','Осы браузерде сақталған')+'</p>'+listing()+plan()+insights()+upload('restore','.err,application/octet-stream',t('Восстановить копию','Көшірмені қалпына келтіру')):page==='settings'?settings():editor()
}
function modal(title,content){
 dialog.innerHTML='<div class="row"><h3>'+title+'</h3>'+btn('close',i('x'),'',t('Закрыть','Жабу'))+'</div>'+content
 dialog.showModal()
}
const link=b=>{const u=URL.createObjectURL(b);urls.push(u);return u}
const model=x=>{
 const val=localStorage['model'+x]
 if(x===3)return val||''
 const list=cap.models?.[x]||[]
 if(x===0&&val==='@first')return list[0]||''
 if(list.includes(val))return val
 return ''
}
function settings(){
 return '<section class="narrow"><h2>'+t('Настройки','Баптаулар')+'</h2><div class="panel"><h3>'+t('Язык интерфейса','Интерфейс тілі')+'</h3>'+languages()+'</div><div class="panel"><h3>'+t('Модели AI','AI модельдері')+'</h3><p class="provider-badge">'+esc((cap.provider||'local').toUpperCase())+' · '+state(cap.remote||cap.local)+'</p><p>Qwen3 1.7B · '+state(cap.local)+'<br>Piper · ISSAI KazakhTTS · '+state(cap.piper)+'<br>Sana Classic · '+(cap.free_media?.image?'API · rate limited':state(false))+'<br>Gemini 3.8 Flash-Lite TTS · '+state(cap.free_media?.tts)+'<br>FFmpeg MP4 · '+state(cap.video)+'</p>'+catalog()+'<a href="https://github.com/lov0u/freellmapi#readme" target="_blank" rel="noreferrer">'+t('Документация','Құжаттама')+' ↗</a></div>'+guestAdminPanel()+'<p>ISSAI KazakhTTS · CC BY 4.0 · <a href="https://github.com/IS2AI/Kazakh_TTS">IS2AI</a></p></section>'
}
const state=v=>v?t('доступно','қолжетімді'):t('нет подключения','қосылмаған')
const languages=()=>'<div class="row">'+btn('ru','Русский '+(!kk&&!en?i('check'):''),'chip')+btn('kk','Қазақша '+(kk?i('check'):''),'chip')+btn('en','English '+(en?i('check'):''),'chip')+'</div>'
const field=(label,key,v,ph='',len=2000)=>'<label>'+label+'<textarea maxlength="'+len+'" data-key="'+key+'" placeholder="'+esc(ph)+'">'+esc(v)+'</textarea></label>'
const dl=(file,name)=>'<a class="chip" href="'+link(file)+'" download="'+esc(name)+'">'+i('download')+t('Скачать','Жүктеп алу')+'</a>'
function editor(){
 return '<section class="narrow"><div class="row">'+btn('projects',i('arrow-left'),'',t('Проекты','Жобалар'))+'<input class="title" data-key="title" maxlength="75" value="'+esc(p.title)+'" placeholder="'+formats()[p.kind]+'">'+btn('save',i('save'),'',t('Сохранить','Сақтау'))+'</div><div class="tabs">'+sections().map((s,x)=>btn('tab:'+x,i(names[x])+s,x===tab?'active':'')).join('')+'</div><div class="panel">'+[script,images,speech,montage][tab]()+'</div>'+pipePanel()+v11Panel()+production()+'<p>'+t('Автосохранение в этом браузере. При обработке файлы отправляются в ваше облако.','Осы браузерде автоматты түрде сақталады. Өңдеу кезінде файлдар бұлтыңызға жіберіледі.')+'</p></section>'
}
function generate(n,ready){
 return ready?btn('gen:'+n,i('sparkles')+[t('Создать текст','Мәтін жасау'),t('Создать изображение','Сурет жасау'),t('Озвучить','Дыбыстау')][n],'primary'):'<p>'+t('Модель не подключена.','Модель қосылмаған.')+' '+btn('settings',t('Настройки AI','AI баптаулары'),'text')+'</p>'
}
function script(){
 return '<h3>'+t('Генератор сценариев','Сценарий генераторы')+'</h3>'+modes()+field(t('Идея','Идея'),'idea',p.idea,t('О чём будет ваше видео?','Видео не туралы болады?'),650)+'<div class="row">'+generate(0,cap.local||model(0)&&cap.remote)+btn('scriptLang',p.lang==='en'?'English':p.lang==='kk'?'Қазақша':'Русский','chip')+'</div><p>'+esc(model(0)||(cap.local?'Qwen3 1.7B':state(false)))+' · '+t('Проверьте текст перед использованием','Қолданар алдында мәтінді тексеріңіз')+'</p>'+(p.draft?field(t('Вариант AI','AI нұсқасы'),'draft',p.draft)+btn('use',t('Вставить в сценарий','Сценарийге қосу'),'chip'):'')+field(sections()[0],'script',p.script,t('Напишите или вставьте текст','Мәтінді жазыңыз немесе қойыңыз'),8000)+'<div class="row">'+btn('copy',i('copy')+t('Копировать','Көшіру'),'chip')+btn('tospeech',i('mic')+sections()[2],'chip')+'</div>'+searchPanel()
}
const upload=(name,accept,s,multi='')=>'<label class="upload">'+i('upload')+s+'<input type="file" id="'+name+'" accept="'+accept+'" '+multi+'></label>'
function images(){
 return '<h3>'+t('Генерация изображений','Сурет жасау')+'</h3>'+field(t('Описание','Сипаттама'),'prompt',p.prompt)+v11ImageButton()+(model(1)?generate(1,cap.remote&&model(1)):'')+(!model(1)?'<p>'+t('Можно также добавить собственные фото.','Өз суретіңізді де қосуға болады.')+'</p>':'')+upload('media','image/*',t('Добавить фото','Сурет қосу'),'multiple')+p.scenes.filter(s=>!s.video).map(s=>'<img class="preview" src="'+link(s.file)+'">'+dl(s.file,s.file.name||'image.png')).join('')+btn('tab:3',sections()[3]+i('arrow-up-right'),'chip')
}
function speech(){
 return '<h3>'+t('Озвучка','Дыбыстау')+'</h3>'+field(t('Текст для озвучки','Дыбыстау мәтіні'),'speech',p.speech,'Сәлем, достар!')+(!model(2)?'<label>'+t('Голос','Дауыс')+' · Piper ISSAI<select data-key="speaker">'+['M2','Исекe · M1','F3','Рая · F1','F1 · TTS2','F2'].map((n,j)=>'<option value="'+j+'" '+(p.speaker==j?'selected':'')+'>'+n+'</option>').join('')+'</select></label>':'')+v11SpeechButton()+((cap.piper||model(2)&&cap.remote)?generate(2,true):'')+(p.audio?'<audio controls src="'+link(p.audio)+'"></audio>'+dl(p.audio,p.audio.name||'voice.wav')+btn('tab:3',sections()[3]+i('arrow-up-right'),'chip'):'')
}
function montage(){
 const duration=p.scenes.reduce((a,s)=>a+Number(s.sec),0)
 return '<div class="row"><h3>'+t('Раскадровка','Кадрлар')+'</h3>'+btn('ratio',p.ratio+' '+i('chevron-down'),'chip')+'</div>'+editSettings()+'<p>'+formats()[p.kind]+' · '+(p.resolution||'1080p')+' · '+duration+' '+t('сек.','сек.')+'</p>'+p.scenes.map((s,x)=>'<div class="scene"><div class="row"><b>#'+(x+1)+'</b>'+btn('up:'+x,i('arrow-up'))+btn('down:'+x,i('arrow-down'))+btn('split:'+x,'½','chip','Split')+btn('del:'+x,i('trash-2'))+'</div>'+(s.video?speedControl(s,x):'')+(s.video?'<video controls playsinline src="'+link(s.file)+'"></video>':'<img class="preview" src="'+link(s.file)+'">')+'<div class="row"><label>'+t('Секунд','Секунд')+'<input data-sc="'+x+'" data-prop="sec" type="number" min="1" max="120" value="'+s.sec+'"></label>'+(s.video?'<label>'+t('Начало, с','Басы, с')+'<input data-sc="'+x+'" data-prop="start" type="number" min="0" value="'+s.start+'"></label>':btn('zoom:'+x,(s.zoom?'✓ ':'')+t('Приближение','Жақындату'),'chip'))+'</div>'+(s.video?'':'<label>'+t('Центр кадра','Кадр ортасы')+'<input type="range" min="0" max="100" data-sc="'+x+'" data-prop="focus" value="'+Number(s.focus??50)+'"></label>')+'<label>'+t('Субтитры','Субтитр')+'<input data-sc="'+x+'" data-prop="caption" maxlength="120" value="'+esc(s.caption)+'"></label>'+(s.cues?.length?'<small>'+s.cues.length+' · '+v11msg('Уақыттық субтитрлер','Субтитры по времени','Timed subtitles')+'</small>':'')+'</div>').join('')+upload('media','image/*,video/*',t('Добавить фото и видео','Фото және видео қосу'),'multiple')+'<p>'+t('До 12 сцен, 5 минут и 95 МБ. Кадр обрезается по центру.','12 кадрға, 5 минутқа және 95 МБ-қа дейін. Кадр ортасынан қиылады.')+'</p>'+btn('tab:2',i('mic')+sections()[2],'chip')+(p.audio?'<audio controls src="'+link(p.audio)+'"></audio>'+btn('mute',t('Убрать озвучку','Дауысты алып тастау'),'chip'):'')+upload('music','audio/*',t('Музыка','Музыка'))+(p.music?'<audio controls preload="none" src="'+link(p.music)+'"></audio>'+btn('unmusic',esc(p.music.name)+i('x'),'chip'):'')+'<p>'+t('Озвучка заменяет звук видео и обрезается по длине монтажа.','Дыбыстау видео дыбысын алмастырады және видео ұзақтығына сай қиылады.')+'</p>'+'<label>MP4 resolution<select data-key="resolution"><option value="720p" '+(p.resolution==='720p'?'selected':'')+'>720p</option><option value="1080p" '+(!['720p','2160p'].includes(p.resolution)?'selected':'')+'>1080p</option><option value="2160p" '+(p.resolution==='2160p'?'selected':'')+'>2160p (upscale)</option></select></label>'+soundOptions()+((p.speech||p.script)&&p.scenes.length?btn('captions',en?'Split text into subtitles':t('Разбить текст на субтитры','Мәтінді субтитрге бөлу'),'chip'):'')+checks()+btn('preview',i('play')+t('Просмотр','Көру'),'chip')+btn('export',i('download')+t('Экспорт MP4','MP4 экспорттау'),'primary')+(result?'<video id="output" controls playsinline src="'+link(result)+'"></video>'+(result.preview?'':dl(result,'ERR.mp4')+shareButton()):'')
}
const saved=()=>t('Сохранено','Сақталды')
const error=()=>t('Не удалось сохранить. Проверьте память устройства.','Сақталмады. Құрылғы жадын тексеріңіз.')
function save(){p.date=Date.now();return store().catch(e=>toast(e.message))}
function refresh(){result=null;save();draw()}
function change(a){page=a;draw();scrollTo(0,0)}
function create(kind,tool){
 p={id:Date.now(),title:'',kind,ratio:kind===2?'9:16':'16:9',scenes:[],speaker:3,lang:en?'en':kk?'kk':'ru',mode:'script'}
 tab=tool;result=null;change('edit')
}
const missing=()=>t('Добавьте текст','Мәтін қосыңыз')
async function job(n,preview=false){
 let data,path
 if(n===3){
  if(!p.scenes.length) return toast(t('Добавьте сцены','Кадр қосыңыз'))
  data=new FormData()
  data.append('config',JSON.stringify({preview,quality:p.quality,fps:p.fps,mbps:p.mbps||8,dialogue:p.dialogue,musicGain:p.musicGain,effects:p.effects,effect:p.effect,ratio:p.ratio,resolution:p.resolution||'1080p',scenes:p.scenes.map(({file,pipeVoice,pipeKey,...s})=>s)}))
  p.scenes.forEach(s=>data.append('scene',s.file))
  for(let k of ['audio','music','fx'])if(p[k])data.append(k,p[k])
  path='/render'
 }else{
  let text=(p[['idea','prompt','speech'][n]]||'').trim()
  if(!text)return toast(missing())
  if(n===0&&p.mode!=='translate'){
   if(p.story)text+='\n'+p.story
   if(cap.roles?.includes(p.mode)&&p.script)text+='\n'+p.script
   if(text.length>2500)return toast(tr('Сократите контекст до 2500 символов','Мәтінді 2500 таңбаға дейін қысқартыңыз','Shorten to 2500 characters'))
  }
  data=JSON.stringify({text,mode:p.mode,model:model(n),voice:model(3),lang:p.lang,speaker:p.speaker})
  path='/api/'+['script','image','speech'][n]
 }
 busy=true
 modal(t('Обработка','Өңдеу'),'<p>'+t('Оставьте страницу открытой','Бетті жаппаңыз')+'</p><progress></progress>')
 try{
  const r=await fetch(path,{method:'POST',headers:{'x-studio':'1',...(n===3?{}:{'Content-Type':'application/json'})},body:data})
  if(!r.ok&&n!==3){
   const code=(await r.json().catch(()=>({}))).detail
   if(typeof code==='string'&&/^[a-z_]{1,32}$/.test(code))throw Error('FreeLLMAPI · '+code+' · '+tr('Обновите модели в настройках','Баптауларда тізімді жаңартыңыз','Refresh models in settings'))
  }
  if(!r.ok)throw Error(r.status===429?t('Сервер занят','Сервер бос емес'):n===3?t('Проверьте размер, формат и длительность файлов','Файл пішімін, өлшемін және ұзақтығын тексеріңіз'):t('Ошибка модели. Проверьте настройки AI.','Модель қатесі. AI баптауларын тексеріңіз.'))
  if(n===0){const response=await r.json(),answer=response.text;if(model(0)&&model(0)!==response.model)toast('FreeLLMAPI → '+response.model);if(p.mode==='script'&&!p.script)p.script=answer;else p.draft=answer}
  if(n===1)add(await r.blob())
  if(n===2)p.audio=new File([await r.blob()],r.headers.get('content-type').includes('mpeg')?'voice.mp3':'voice.wav',{type:r.headers.get('content-type')})
  if(n===3){result=await r.blob();result.preview=preview;draw();setTimeout(()=>main.querySelector('#output')?.scrollIntoView({block:'center'}),10)}
  else refresh()
 }catch(e){toast(e.message)}
 finally{busy=false;dialog.close()}
}
function add(file){
 if(p.pipeline&&!p.pipelineOutput&&p.scenes.length<p.autoPlan?.length&&!file.type.startsWith('image/'))return toast('Pipeline: image required')
 if(p.scenes.length>=12)return toast(t('Максимум 12 сцен','Ең көбі 12 кадр'))
 const index=p.scenes.length,plan=p.autoPlan?.[index],video=file.type.startsWith('video')
 p.scenes.push({file,sec:plan?.sec||5,start:0,caption:'',video,zoom:!video&&(!!plan||p.kind===0),...(plan?{autoIndex:index,cues:v11Cues(plan.narration,plan.sec),...(p.pipeline&&!p.pipelineOutput?{pipeKey:p.pipeline.id}:{})}:{})})
}
document.addEventListener('input',e=>{
 const el=e.target,d=el.dataset
 if(d.model!=null){localStorage['model'+d.model]=el.value.trim();return}
 if(busy)return
 if(d.key)p[d.key]=el.value
 else if(d.sc!=null){p.scenes[d.sc][d.prop]=d.prop==='caption'?el.value:Number(el.value);if(['caption','sec'].includes(d.prop))delete p.scenes[d.sc].cues}
 else return
 result=null;$('#output')?.parentNode.querySelectorAll('#output,#output+a,[data-do=share]').forEach(v=>v.remove());save()
 if($('#estimate'))$('#estimate').textContent=estimate()
 if($('#quality'))$('#quality').outerHTML=checks()
})
document.addEventListener('change',e=>{
 let el=e.target
 if(busy)return
 if(el.type==='file'&&el.files.length){
 if(el.id==='restore')return restore(el.files[0])
 if(el.id==='media')Array.from(el.files).forEach(add)
 else p[el.id]=el.files[0]
 refresh()
 }else if(el.dataset.prop==='sec'||el.dataset.key==='effect')draw()
})
dialog.oncancel=e=>{if(busy)e.preventDefault()}
document.addEventListener('click',async e=>{
 let el=e.target.closest('[data-do]')
 if(!el||busy)return
 let [a,k]=el.dataset.do.split(':'),n=Number(k)
 dialog.close()
 if(['listen','cartoon','editfilm','submitfilm','ctrl','jobs','sync','halt'].includes(a))return studioAction(el.dataset.do,el)
 if(['home','projects','settings'].includes(a)){await writeChain;return change(a)}
 if(a==='lang')return modal(t('Язык','Тіл'),languages())
 if(a==='ru'||a==='kk'||a==='en'){localStorage.lang=a;kk=a==='kk';en=a==='en';return draw()}
 if(a==='new')return modal(fresh(),cards()+'<p><a href="/watch.html">'+(en?'Watch sample':t('Смотреть пример','Үлгіні көру'))+' · MP4</a></p>')
 if(a==='format'&&n===0)return modal(formats()[0],btn('cartoon',i('play')+'Көлдегі жұлдыз','primary')+btn('customfilm',i('image')+tr('Свои материалы','Өз файлдарым','Own media'),'chip'))
 if(a==='customfilm')return create(0,3)
 if(a==='format')return create(n,3)
 if(a==='tool')return create(1,n)
 if(a==='open'){try{p=await loadProject(n)}catch(e){return toast(e.message)};tab=p.scenes.length?3:p.speech?2:p.prompt?1:0;result=null;return change('edit')}
 if(a==='remove')return modal(t('Удалить проект?','Жобаны жою керек пе?'),btn('yes:'+k,t('Удалить','Жою'),'primary'))
 if(a==='yes'){await store('delete',n);return draw()}
 if(a==='save'){try{p.date=Date.now();await store();toast(saved())}catch(e){toast(e.message)}return}
 if(a==='tab'){tab=n;return change('edit')}
 if(a==='close')return
 if(a.startsWith('guestAdmin'))return guestAdminAction(a)
 if(a==='pipeline')return pipeAction()
 if(a.startsWith('v11'))return v11Action(a)
 if(a==='captions')return autoCaptions()
 if(a==='share')return shareClip()
 if(a==='search')return search()
 if(a==='use'){p.script=[p.script,p.draft].filter(Boolean).join('\n');p.draft=''}
 if(a==='duplicate'){const {kind,story,speaker,lang,ratio}=p;await save();create(kind,0);Object.assign(p,{story,speaker,lang,ratio});refresh();return}
 if(a==='backup')return backup()
 if(a==='preview')return job(3,true)
 if(a==='gen'||a==='export')return job(a==='export'?3:n)
 if(a==='copy'&&!p.script)return toast(missing())
 if(a==='copy'){try{await navigator.clipboard.writeText(p.script||'');toast(t('Скопировано','Көшірілді'))}catch{toast(t('Выделите текст','Мәтінді таңдаңыз'))}return}
 if(a==='tospeech'){if(!p.script)return toast(missing());if(p.script.length>2000)return toast(en?'Limit 2,000 characters':t('Максимум 2000 символов','2000 таңбаға дейін'));p.speech=p.script.slice(0,2000);tab=2}
 if(a==='scriptLang')p.lang=p.lang==='kk'?'en':p.lang==='en'?'ru':'kk'
 if(a==='ratio')p.ratio=p.ratio==='16:9'?'9:16':'16:9'
 if(a==='split'){
  const scene=p.scenes[n],sec=Number(scene.sec)
  if(p.scenes.length>=12||sec<2||!Number.isInteger(sec))return toast(tr('Нужно ≥ 2 с и место для сцены','Кемі 2 с және бос орын қажет','Need ≥2s and a free slot'))
  const first=Math.floor(sec/2)
  delete scene.cues; p.scenes.splice(n,1,{...scene,sec:first},{...scene,sec:sec-first,start:Number(scene.start||0)+first*(scene.speed||1)})
 }
 if(a==='del')p.scenes.splice(n,1)
 if(a==='zoom')p.scenes[n].zoom=!p.scenes[n].zoom
 if(a==='up'&&n>0)p.scenes.splice(n-1,0,...p.scenes.splice(n,1))
 if(a==='down')p.scenes.splice(n+1,0,...p.scenes.splice(n,1))
 if(a==='mute')delete p.audio
 if(a==='unmusic')delete p.music
 refresh()
})
async function init(){
 draw()
 fetch('/api/status').then(r=>r.json()).then(c=>{cap=c;if(page==='settings'||(page==='edit'&&!main.contains(document.activeElement)))draw()}).catch(()=>{cap={remote:false,reason:'network'};if(page==='settings')draw();toast(state(false))})
 const req=indexedDB.open('errAI',2)
 req.onupgradeneeded=e=>{if(e.oldVersion<1)req.result.createObjectStore('projects',{keyPath:'id'});req.result.createObjectStore('assets')}
 req.onsuccess=async()=>{db=req.result;await store('getAll',undefined);if(page==='home'||page==='projects')draw()}
 req.onerror=()=>toast(error())
}
init()

