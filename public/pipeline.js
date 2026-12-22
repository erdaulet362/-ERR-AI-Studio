// V13 uses the existing V11 adapters, editor and IndexedDB assets.
const pipeText=(kk,ru,en)=>v11msg(kk,ru,en)
const pipeLimit=64*1024*1024
const pipeVoice=()=>p.v11Voice||'Kore'
const pipeSource=()=>String(p.script||p.draft||'').trim()
function pipeIdentity(plan,source,ratio,voice){return JSON.stringify([plan,source,ratio,voice])}
function pipePanel(){
 const n=p.autoPlan?.length||0
 const count=p.scenes.filter(s=>s.pipeVoice).length
 const out=p.pipelineOutput
 return '<div class="panel"><h3>AI · '+pipeText('Толық видео жасау','Создать видео целиком','Create full video')+'</h3><p>'+pipeText('Gemini → Sana → Gemini TTS → субтитр → MP4. 720p. Кадрлар кезекпен сақталады.','Gemini → Sana → Gemini TTS → субтитры → MP4. 720p. Кадры сохраняются по очереди.','Gemini → Sana → Gemini TTS → subtitles → MP4. 720p. Each scene is saved.')+'</p>'+
 (n?'<p>'+esc(p.scenes.length)+' / '+n+' · '+pipeText('Кадр','Кадры','Stills')+' · '+count+' / '+n+' · '+pipeText('Дауыс','Голос','Voice')+'</p>':'')+
 (p.pipeline?.error?'<p role="status">'+esc(p.pipeline.error)+'</p>':'')+
 btn('pipeline',p.pipeline?pipeText('Жалғастыру / MP4','Продолжить / MP4','Resume / MP4'):pipeText('Автоматты видео','Автоматическое видео','Automatic video'),'primary')+
 (out?'<p>'+pipeText('Соңғы сақталған MP4','Последний сохранённый MP4','Last saved MP4')+'</p><video controls playsinline preload="metadata" src="'+link(out)+'"></video>'+dl(out,'ERR-auto.mp4'):'')+'</div>'
}
async function pipeCheckpoint(){
 p.date=Date.now()
 // Unlike the editor autosave, persistence errors must interrupt generation.
 await store()
}
function pipeStatus(s){$('#pipe-progress').textContent=s}
async function pipeJSON(path,data){
 const r=await fetch(path,{method:'POST',headers:{'x-studio':'1','Content-Type':'application/json'},body:JSON.stringify(data)})
 if(!r.ok){const e=await r.json().catch(()=>({}));throw Error(typeof e.detail==='string'?e.detail:'HTTP '+r.status)}
 return r.json()
}
async function pipeRender(){
 const form=new FormData()
 const scenes=p.scenes.map(({file,pipeVoice,pipeKey,...s})=>s)
 form.append('config',JSON.stringify({ratio:p.ratio,resolution:'720p',fps:24,quality:26,mbps:3,scenes,dialogue:1}))
 p.scenes.forEach(s=>form.append('scene',s.file))
 form.append('audio',p.audio)
 const size=p.scenes.reduce((a,s)=>a+s.file.size,0)+p.audio.size
 if(size>95000000)throw Error('95 MB input limit')
 const r=await fetch('/render',{method:'POST',headers:{'x-studio':'1'},body:form})
 if(!r.ok)throw Error('MP4 HTTP '+r.status)
 const blob=await r.blob()
 if(blob.type!=='video/mp4'||blob.size<24||blob.size>pipeLimit)throw Error('MP4 format / 64 MiB limit')
 const head=new Uint8Array(await blob.slice(4,8).arrayBuffer())
 if(String.fromCharCode(...head)!=='ftyp')throw Error('MP4 header')
 return new File([blob],'ERR-auto.mp4',{type:'video/mp4'})
}
async function pipeAction(){
 if(!db)return toast(pipeText('Сақтау қолжетімсіз','Хранилище недоступно','Storage unavailable'))
 if(p.pipelineOutput&&p.pipeline?.stage==='ready')return toast(pipeText('Дайын MP4 төменде. Жаңа видеоға жеке жоба ашыңыз.','MP4 сохранён ниже. Для нового видео откройте отдельный проект.','MP4 saved below. Open another project for a new video.'))
 const source=pipeSource()
 if(!source&&!String(p.idea||'').trim())return toast(missing())
 if(!p.pipeline&&(p.scenes.length||p.audio||p.music))return toast(pipeText('Бар медиа сақталады. Автоматты өндіріс үшін бос жоба таңдаңыз.','Существующее медиа сохранено. Для автопроизводства выберите пустой проект.','Existing media is preserved. Choose an empty project for auto production.'))
 if(!v11Confirm())return
 if(!confirm(pipeText('Кадр сипаттамалары Pollinations қызметіне жіберіледі. Құпия дерек қоспаңыз. Жалғастыру?','Описания кадров отправляются в Pollinations. Не добавляйте личные данные. Продолжить?','Image descriptions go to Pollinations. Do not include private data. Continue?')))return
 busy=true
 modal('AI · MP4','<p id="pipe-progress" role="status"></p><progress></progress>')
 try{
  pipeStatus(pipeText('Модельдер тексерілуде','Проверка моделей','Checking models'))
  const res=await fetch('/api/status?refresh=true')
  if(!res.ok)throw Error('Status HTTP '+res.status)
  cap=await res.json()
  if(!p.pipeline){
   if(!cap.free_media?.image||!cap.free_media?.tts||!cap.video)throw Error('Sana / Gemini TTS / FFmpeg unavailable')
   let script=source
   if(!script){
    const m=model(0)||cap.models?.[0]?.[0]
    if(!m||!cap.remote)throw Error('Gemini chat unavailable')
    pipeStatus('Gemini · script')
    const response=await pipeJSON('/api/script',{text:p.idea.trim(),mode:'script',model:m,lang:p.lang})
    if(typeof response.text!=='string'||!response.text.trim())throw Error('Empty script')
    script=response.text.trim();p.script=script
    await pipeCheckpoint()
   }
   const plan=v11Parse(script)
   p.autoPlan=plan
   p.pipeline={id:crypto.randomUUID(),key:pipeIdentity(plan,script,p.ratio,pipeVoice()),stage:'images',voice:pipeVoice(),nextImageAt:0}
   p.resolution='720p'
   await pipeCheckpoint()
  }
  const plan=p.autoPlan,run=p.pipeline,key=pipeIdentity(plan,pipeSource(),p.ratio,pipeVoice())
  if(run.key!==key||!Array.isArray(plan)||p.scenes.length>plan.length||p.scenes.some((s,i)=>s.autoIndex!==i||s.pipeKey!==run.id||s.video||!s.file))throw Error('Project changed — create a separate project or restore checkpoint')
  if(!cap.video)throw Error('FFmpeg unavailable')
  if(p.audio&&run.stage!=='render')throw Error('Existing audio — use manual export or a separate project')
  if(p.scenes.length<plan.length&&!cap.free_media?.image)throw Error('Sana unavailable')
  if(p.scenes.some(s=>!s.pipeVoice)||p.scenes.length<plan.length){if(!cap.free_media?.tts)throw Error('Gemini TTS unavailable')}
  run.error='';await pipeCheckpoint()
  // Persist rate-limit start before each request. A reload cannot bypass it.
  while(p.scenes.length<plan.length){
   const i=p.scenes.length,s=plan[i]
   const delay=Math.max(0,Math.min(46000,Number(run.nextImageAt||0)-Date.now()))
   if(delay){pipeStatus('Sana · '+Math.ceil(delay/1000)+' s');await new Promise(resolve=>setTimeout(resolve,delay))}
   run.nextImageAt=Date.now()+46000
   await pipeCheckpoint()
   pipeStatus('Sana · '+(i+1)+' / '+plan.length)
   const blob=await v11Request('/api/free-image',{text:s.visual,ratio:p.ratio})
   if(blob.type!=='image/png'||!blob.size||blob.size>8000000)throw Error('PNG format / size')
   p.scenes.push({file:new File([blob],'sana-'+(i+1)+'.png',{type:'image/png'}),autoIndex:i,pipeKey:run.id,sec:s.sec,start:0,caption:'',video:false,zoom:true})
   await pipeCheckpoint()
  }
  run.stage='voice'
  for(const [i,s] of plan.entries()){
   if(p.scenes[i].pipeVoice)continue
   pipeStatus('Gemini TTS · '+(i+1)+' / '+plan.length)
   const blob=await v11Request('/api/free-speech',{text:s.narration,voice:run.voice,free_tier:true})
   const pcm=v11PCM(await blob.arrayBuffer())
   const sec=Math.max(s.sec,Math.ceil(pcm.length/48000))
   if(sec>120)throw Error('Scene > 120s')
   p.scenes[i].pipeVoice=new File([blob],'scene-'+(i+1)+'.wav',{type:'audio/wav'})
   await pipeCheckpoint()
  }
  const pcm=[],secs=[],cues=[]
  for(const [i,s] of plan.entries()){
   const raw=v11PCM(await p.scenes[i].pipeVoice.arrayBuffer())
   const duration=raw.length/48000
   pcm.push(raw);secs.push(Math.max(s.sec,Math.ceil(duration)));cues.push(v11Cues(s.narration,duration))
  }
  if(secs.some(s=>s>120)||secs.reduce((a,b)=>a+b,0)>300||cues.flat().length>60)throw Error('Timeline / subtitle limit')
  p.audio=v11Wav(pcm,secs)
  p.speech=plan.map(s=>s.narration).join('\n')
  p.scenes.forEach((s,i)=>Object.assign(s,{sec:secs[i],caption:'',cues:cues[i]}))
  run.stage='render';await pipeCheckpoint()
  pipeStatus('FFmpeg · 720p')
  p.pipelineOutput=await pipeRender()
  run.stage='ready'
  try{await pipeCheckpoint()}catch(e){delete p.pipelineOutput;run.stage='render';throw e}
  tab=3;result=p.pipelineOutput;toast(pipeText('MP4 дайын','MP4 готов','MP4 ready'))
 }catch(e){
  if(p.pipeline){p.pipeline.error=String(e.message).slice(0,180);try{await pipeCheckpoint()}catch{}}
  toast(e.message)
 }finally{busy=false;dialog.close();draw()}
}
