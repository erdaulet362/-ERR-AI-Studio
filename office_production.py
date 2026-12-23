"""Sequential Office video production. Reuses V11 adapters and FFmpeg; never publishes."""
import io, json, math, time, wave
from pathlib import Path

class Upload:
    def __init__(self,data):
        self.file=io.BytesIO(data); self.size=len(data)

class Form(dict):
    def getlist(self,key):
        value=self[key]
        return value if isinstance(value,list) else [value]
    def multi_items(self):
        for key,value in self.items():
            if isinstance(value,list):
                for item in value: yield key,item
            else: yield key,value

def wav_pcm(data):
    with wave.open(io.BytesIO(data),'rb') as w:
        if (w.getnchannels(),w.getsampwidth(),w.getframerate())!=(1,2,24000):
            raise ValueError('speech WAV must be mono PCM16 24kHz')
        frames=w.readframes(w.getnframes())
        if not frames: raise ValueError('empty speech WAV')
        return frames,w.getnframes()/24000

def combined_wav(parts,seconds):
    out=io.BytesIO()
    with wave.open(out,'wb') as w:
        w.setparams((1,2,24000,0,'NONE',''))
        for pcm,sec in zip(parts,seconds):
            target=sec*24000*2
            if len(pcm)>target: raise ValueError('speech exceeds scene duration')
            w.writeframes(pcm+bytes(target-len(pcm)))
    return out.getvalue()

def stamps(value,vtt=False):
    ms=round(value*1000);h,ms=divmod(ms,3600000);m,ms=divmod(ms,60000);s,ms=divmod(ms,1000)
    return f'{h:02}:{m:02}:{s:02}{"." if vtt else ","}{ms:03}'

def subtitle_files(scenes,seconds):
    srt=[];vtt=['WEBVTT',''];start=0
    for i,(scene,sec) in enumerate(zip(scenes,seconds),1):
        end=start+sec;text=scene['narration'].strip()
        srt.extend([str(i),f'{stamps(start)} --> {stamps(end)}',text,''])
        vtt.extend([f'{stamps(start,True)} --> {stamps(end,True)}',text,''])
        start=end
    return '\n'.join(srt), '\n'.join(vtt)

def produce(payload,folder,progress=lambda stage,n,total:None,image_fn=None,speech_fn=None,sleep_fn=time.sleep):
    from video import build
    if image_fn is None:
        from free_media import image as image_fn
    if speech_fn is None:
        from free_media import speech
        from free_router import router
        speech_fn=lambda text,voice:speech(router,text,voice)
    folder=Path(folder);folder.mkdir(parents=True,exist_ok=False)
    scenes=payload['scenes'];ratio=payload['ratio'];voice=payload.get('voice','Kore')
    images=[];pcm=[];seconds=[];total=len(scenes)
    for i,scene in enumerate(scenes):
        if i: sleep_fn(46)
        progress('image',i,total)
        images.append(image_fn(scene['visual'],ratio))
        progress('speech',i,total)
        raw,duration=wav_pcm(speech_fn(scene['narration'],voice))
        sec=max(int(scene['sec']),math.ceil(duration))
        if sec>120: raise ValueError('scene exceeds 120 seconds')
        pcm.append(raw);seconds.append(sec)
    if sum(seconds)>300: raise ValueError('video exceeds 300 seconds')
    config={'ratio':ratio,'resolution':payload['resolution'],'fps':24,'quality':21,'mbps':3 if payload['resolution']=='720p' else 5,
        'scenes':[{'sec':sec,'video':False,'zoom':True,'focus':50,'caption':'',
                   'cues':[{'text':scene['narration'],'start':0,'end':min(duration,sec)}]}
                  for scene,sec,duration in zip(scenes,seconds,[len(x)/48000 for x in pcm])]}
    audio=combined_wav(pcm,seconds)
    form=Form(config=json.dumps(config),scene=[Upload(x) for x in images],audio=Upload(audio))
    progress('render',0,1);build(form,folder)
    (folder/'out.mp4').replace(folder/'video.mp4')
    srt,vtt=subtitle_files(scenes,seconds)
    (folder/'subtitles.srt').write_text(srt,encoding='utf-8')
    (folder/'subtitles.vtt').write_text(vtt,encoding='utf-8')
    manifest={'project':payload['project'],'status':'done','duration':sum(seconds),'scenes':len(scenes),
              'files':['video.mp4','subtitles.srt','subtitles.vtt']}
    (folder/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2),encoding='utf-8')
    progress('done',1,1)
    return manifest
