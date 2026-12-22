// Free media workflow: actual generated stills, not generative video.
const v11msg=(kkText,ruText,enText)=>en?enText:kk?kkText:ruText
function v11Parse(text){
 const blocks=text.split(/^\s*(?:\d+[.)]\s*)?(?:\*\*)?(?:SCENE|СЦЕНА|КӨРІНІС|КАДР)\s*\d+\s*(?:\*\*)?\s*[:.]?\s*$/gim).slice(1)
 const result=blocks.map(b=>{
  const fields={}
  const re=/^\s*(?:\*\*)?(DURATION|VISUAL|CAMERA|NARRATION|SOUND|ҰЗАҚТЫҒЫ|КӨРІНІС|КАМЕРА|ДЫБЫСТАУ|ДИКТОР|ДЛИТЕЛЬНОСТЬ|ВИЗУАЛ|ОЗВУЧКА|ЗВУК)(?:\*\*)?\s*:\s*(?:\*\*)?\s*/gim
  const matches=[...b.matchAll(re)]
  matches.forEach((m,i)=>fields[m[1].toUpperCase()]=b.slice(m.index+m[0].length,matches[i+1]?.index??b.length).trim())
  const visual=fields.VISUAL||fields.ВИЗУАЛ||fields.КӨРІНІС
  const narration=fields.NARRATION||fields.ОЗВУЧКА||fields.ДЫБЫСТАУ||fields.ДИКТОР
  const duration=fields.DURATION||fields.ДЛИТЕЛЬНОСТЬ||fields.ҰЗАҚТЫҒЫ||''
  const sec=Number(duration.match(/^\d+(?=\s|$)/)?.[0])
  if(!visual||!narration||visual.length>950||narration.length>1000||!Number.isInteger(sec)||sec<1||sec>120)throw Error('SCENE / DURATION / VISUAL / NARRATION')
  return {visual,narration,sec}
 })
 if(!result.length||result.length>12||result.some(s=>!s.visual||!s.narration)||result.reduce((a,s)=>a+s.sec,0)>300)throw Error('SCENE / DURATION / VISUAL / NARRATION')
 return result
}
function v11Panel(){
 const plan=p.autoPlan||[]
 return '<details class="panel" open><summary>V11 · '+v11msg('Автоматты өндіріс','Автопроизводство','Auto production')+'</summary><p>'+v11msg('Сценарий → Sana кадрлары → Gemini TTS → MP4. Сурет сұраулары Pollinations қызметіне жіберіледі, жеке дерек қоспаңыз.','Сценарий → кадры Sana → Gemini TTS → MP4. Запросы изображений отправляются в Pollinations; не добавляйте личные данные.','Script → Sana stills → Gemini TTS → MP4. Image prompts go to Pollinations; do not include personal information.')+'</p>'+
 (!plan.length?btn('v11plan',v11msg('Сценарийден кадр жоспарын жасау','Подготовить раскадровку','Prepare storyboard'),'chip'):
 plan.map((s,k)=>'<p><b>'+String(k+1)+'. '+s.sec+' s</b> · '+esc(s.visual)+'<br>'+esc(s.narration)+'</p>').join('')+
 '<p>'+p.scenes.length+' / '+plan.length+' · Sana Classic (46 s)</p>'+
 (p.scenes.length<plan.length?btn('v11next',v11msg('Келесі AI кадрды жасау','Создать следующий AI кадр','Generate next AI still'),'chip')+btn('v11all',v11msg('Қалған кадрларды автоматты жасау','Создать оставшиеся кадры автоматически','Generate remaining stills automatically'),'primary'):
 btn('v11voice',v11msg('Барлық кадрды дыбыстау және субтитр','Озвучить кадры и создать субтитры','Voice scenes and create subtitles'),'primary')+
 btn('tab:3',v11msg('Монтаж және MP4','Монтаж и MP4','Montage and MP4'),'chip')))+
 '</details>'
}
function v11ImageButton(){return '<p>Sana Classic · '+v11msg('Тегін, 46 секундта бір сұрау. Сипаттама Pollinations-қа жіберіледі.','Бесплатно, один запрос за 46 секунд. Описание отправляется в Pollinations.','Free, one request per 46 seconds. Prompt is sent to Pollinations.')+'</p>'+btn('v11image',v11msg('Sana AI сурет жасау','Создать изображение Sana','Generate Sana image'),'primary')}
function v11SpeechButton(){return '<p>Gemini 3.8 Flash-Lite TTS · KK / RU / EN</p>'+ (cap.free_media?.tts?'<label>Voice <select data-key="v11Voice">'+['Kore','Puck','Charon','Zephyr'].map(v=>'<option '+((p.v11Voice||'Kore')===v?'selected':'')+'>'+v+'</option>').join('')+'</select></label>'+btn('v11speech',v11msg('Gemini дыбыстау','Озвучить Gemini','Gemini narration'),'primary'):'<p>'+v11msg('Модель Google каталогында жоқ. Баптауларды жаңартыңыз.','Модель не найдена в каталоге Google. Обновите настройки.','Model not in Google catalog. Refresh settings.')+'</p>')}
function v11Confirm(){return confirm(v11msg('Google AI Studio жобаңыз Free Tier режимінде және төлем қосылмаған ба? Тек сол жағдайда жалғастырыңыз.','Ваш проект Google AI Studio на Free Tier и без биллинга? Продолжайте только в этом случае.','Is your Google AI Studio project on Free Tier with billing disabled? Continue only if yes.'))}
async function v11Request(path,data){
 const r=await fetch(path,{method:'POST',headers:{'x-studio':'1','Content-Type':'application/json'},body:JSON.stringify(data)})
 if(!r.ok){const d=await r.json().catch(()=>({}));throw Error(typeof d.detail==='string'?d.detail:'HTTP '+r.status)}
 return r.blob()
}
function v11PCM(buf){
 const d=new DataView(buf),ascii=(i,n)=>String.fromCharCode(...new Uint8Array(buf,i,n))
 if(buf.byteLength<44||ascii(0,4)!=='RIFF'||ascii(8,4)!=='WAVE')throw Error('WAV')
 let fmt=false
 for(let i=12;i+8<=buf.byteLength;){
  const size=d.getUint32(i+4,true),tag=ascii(i,4),start=i+8
  if(start+size>buf.byteLength)throw Error('WAV')
  if(tag==='fmt '&&size>=16)fmt=d.getUint16(start,true)===1&&d.getUint16(start+2,true)===1&&d.getUint32(start+4,true)===24000&&d.getUint16(start+14,true)===16
  if(tag==='data'&&fmt&&size%2===0&&size)return new Uint8Array(buf,start,size)
  i=start+size+(size%2)
 }
 throw Error('WAV')
}
function v11Wav(chunks,secs){
 const bytes=secs.reduce((a,s)=>a+s*48000,0),out=new Uint8Array(44+bytes),d=new DataView(out.buffer)
 const put=(i,s)=>out.set([...s].map(c=>c.charCodeAt(0)),i)
 put(0,'RIFF');d.setUint32(4,36+bytes,true);put(8,'WAVE');put(12,'fmt ');d.setUint32(16,16,true);d.setUint16(20,1,true);d.setUint16(22,1,true);d.setUint32(24,24000,true);d.setUint32(28,48000,true);d.setUint16(32,2,true);d.setUint16(34,16,true);put(36,'data');d.setUint32(40,bytes,true)
 let offset=44;chunks.forEach((c,i)=>{out.set(c,offset);offset+=secs[i]*48000})
 return new File([out],'voice.wav',{type:'audio/wav'})
}
function v11Cues(text,duration){
 const chunks=[];let line=''
 for(const word of text.split(/\s+/).flatMap(w=>w.match(/.{1,65}/gu)||[])){if((line+' '+word).trim().length>65&&line){chunks.push(line);line=''}line=(line+' '+word).trim()}
 if(line)chunks.push(line)
 const total=chunks.reduce((a,s)=>a+s.length,0);let start=0
 return chunks.map((text,i)=>{const end=i===chunks.length-1?duration:start+duration*text.length/total;const cue={text,start,end};start=end;return cue})
}
async function v11Action(a){
 if(a==='v11plan'){
  if(p.scenes.length||p.audio)return toast(v11msg('Бос жоба қажет: дайын медиа өшірілмейді.','Нужен пустой проект: существующие медиа не удаляются.','Use an empty project; existing media will not be replaced.'))
  try{p.autoPlan=v11Parse(p.script||p.draft||'');p.resolution='720p';tab=1;refresh()}catch(e){toast(e.message)}return
 }
 const speech=a==='v11speech'||a==='v11voice'
 if(speech&&!cap.free_media?.tts)return toast(v11msg('TTS моделі каталогта жоқ','TTS отсутствует в каталоге','TTS not in catalog'))
 if(speech&&!v11Confirm())return
 if(a==='v11voice'&&(p.scenes.length!==p.autoPlan?.length||p.scenes.some((s,i)=>s.autoIndex!==i)))return toast('Storyboard mismatch')
 if(a==='v11speech'&&p.audio&&!confirm(v11msg('Бұрынғы дыбысты ауыстыру?','Заменить текущую озвучку?','Replace current narration?')))return
 if(a==='v11voice'&&p.audio&&!confirm(v11msg('Бұрынғы дыбысты ауыстыру?','Заменить текущую озвучку?','Replace current narration?')))return
 busy=true;modal('V11 · '+v11msg('Өңдеу','Обработка','Processing'),'<p id="v11status"></p><progress></progress>')
 try{
  if(a==='v11all'){
   if(p.scenes.some((s,i)=>s.autoIndex!==i))throw Error('Storyboard mismatch')
   let lastStart=0
   while(p.scenes.length<p.autoPlan.length){
    const index=p.scenes.length,s=p.autoPlan[index]
    const wait=Math.max(0,46000-(Date.now()-lastStart))
    if(wait){$('#v11status').textContent=v11msg('Sana шектеуін күту: 46 секунд','Ожидание лимита Sana: 46 секунд','Waiting for Sana limit: 46 seconds');await new Promise(ok=>setTimeout(ok,wait))}
    $('#v11status').textContent=(index+1)+' / '+p.autoPlan.length
    lastStart=Date.now()
    const blob=await v11Request('/api/free-image',{text:s.visual,ratio:p.ratio})
    add(new File([blob],'sana.png',{type:'image/png'}))
    Object.assign(p.scenes.at(-1),{sec:s.sec,zoom:true,autoIndex:index,cues:v11Cues(s.narration,s.sec)})
    await save()
   }
   tab=1
  }else if(a==='v11image'||a==='v11next'){
   const index=p.scenes.length,s=p.autoPlan?.[index],text=a==='v11next'?s?.visual:p.prompt
   if(!text?.trim())throw Error(missing())
   if(p.scenes.length>=12)throw Error('12 scenes max')
   const blob=await v11Request('/api/free-image',{text,ratio:p.ratio})
   add(new File([blob],'sana.png',{type:'image/png'}))
   if(a==='v11next'){Object.assign(p.scenes.at(-1),{sec:s.sec,zoom:true,autoIndex:index,cues:v11Cues(s.narration,s.sec)});tab=1}
  }else if(a==='v11speech'){
   if(!p.speech?.trim())throw Error(missing())
   p.audio=new File([await v11Request('/api/free-speech',{text:p.speech,voice:p.v11Voice||'Kore',free_tier:true})],'gemini.wav',{type:'audio/wav'})
  }else if(a==='v11voice'){
   const pcm=[],secs=[],cues=[]
   for(const [index,s] of p.autoPlan.entries()){
    $('#v11status').textContent=(index+1)+' / '+p.autoPlan.length
    const raw=v11PCM(await (await v11Request('/api/free-speech',{text:s.narration,voice:p.v11Voice||'Kore',free_tier:true})).arrayBuffer())
    const duration=raw.length/48000,sec=Math.max(s.sec,Math.ceil(duration))
    if(sec>120)throw Error('Scene > 120s')
    pcm.push(raw);secs.push(sec);cues.push(v11Cues(s.narration,duration))
   }
   if(cues.flat().length>60)throw Error('Too many subtitles; shorten narration')
   if(secs.reduce((a,s)=>a+s,0)>300)throw Error('Video > 300s')
   p.audio=v11Wav(pcm,secs);p.speech=p.autoPlan.map(s=>s.narration).join('\n')
   p.scenes.forEach((s,i)=>Object.assign(s,{sec:secs[i],caption:'',cues:cues[i]}));tab=3
  }
  refresh()
 }catch(e){draw();toast(e.message)}
 finally{busy=false;dialog.close()}
}

