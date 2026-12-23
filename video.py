"""Render only uploaded media. No URLs, shell, file names or user-supplied filter expressions."""
import json,subprocess,wave,shutil
from PIL import Image,ImageDraw,ImageFont,ImageOps
try:
 from pillow_heif import register_heif_opener
except ImportError:
 register_heif_opener=lambda:None
import sfx
register_heif_opener()
Image.MAX_IMAGE_PIXELS=25000000
Image.init()
allowed=['-protocol_whitelist','file','-format_whitelist','mov,mp4,m4a,3gp,3g2,mj2,matroska,webm,mp3,wav,flac,aac,ogg']
def call(args,path):
 return subprocess.run(args,check=True,cwd=path,timeout=230,stdout=subprocess.PIPE,stderr=subprocess.PIPE,env={'PATH':'/usr/bin:/bin'}).stdout

def subtitle(text,w,h,name):
 pic=Image.new("RGBA",(w,h))
 d=ImageDraw.Draw(pic)
 for size in range(int(min(w,h)*.053),10,-2):
  f=ImageFont.truetype('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf',size)
  lines=['']
  for word in text.split():
   if d.textlength((lines[-1]+' '+word).strip(),font=f)>w*.78:lines.append('')
   lines[-1]=(lines[-1]+' '+word).strip()
  if len(lines)<=4 and max(d.textlength(s,font=f) for s in lines)<w*.82:break
 text='\n'.join(lines)
 xy=(w//2,h*.73)
 bounds=d.multiline_textbbox(xy,text,font=f,anchor='mm',align='center')
 x,y,r,b=bounds
 if r-x>w*.9 or b-y>h*.47:raise ValueError()
 d.rounded_rectangle((x-size*.5,y-size*.38,r+size*.5,b+size*.38),radius=size*.38,fill=(10,8,18,202))
 d.multiline_text(xy,text,font=f,anchor='mm',align='center',fill='white')
 pic.save(name)

def build(form,path):
 cfg=json.loads(form['config'])
 scenes=cfg['scenes']
 files=form.getlist('scene')
 if not 1<=len(files)==len(scenes)<=12:raise ValueError()
 if sum(v.size for _,v in form.multi_items() if hasattr(v,'size'))>95000000:raise ValueError()
 if sum(len(s.get('cues') or []) for s in scenes)>60:raise ValueError('Too many timed subtitles')
 seconds=[int(s['sec']) for s in scenes]
 total=sum(seconds)
 if min(seconds)<1 or max(seconds)>120 or total>300:raise ValueError()
 preview=cfg.get('preview')
 w,h=(360,640) if preview else (1080,1920)
 if cfg.get('resolution','1080p') not in ('720p','1080p','2160p'):raise ValueError('Invalid resolution')
 if not preview and cfg.get('resolution')=='720p':w,h=720,1280
 if not preview and cfg.get('resolution')=='2160p':w,h=2160,3840
 if cfg['ratio']=='16:9':w,h=h,w
 fps=int(cfg.get('fps',24))
 crf=int(cfg.get('quality',21))
 rate=int(cfg.get('mbps',12 if max(w,h)>1920 else 5))
 if fps not in (24,25,30,60) or crf not in (18,21,26) or rate not in (3,5,8,12,20,35):raise ValueError()
 if preview:fps,crf,rate=24,26,3
 level=('5.2' if fps==60 else '5.1') if max(w,h)>1920 else ('4.2' if fps==60 else '4.0')
 def gain(name,default):
  v=float(cfg.get(name,default))
  if not 0<=v<=1:raise ValueError()
  return v
 args=['ffmpeg','-hide_banner','-loglevel','error','-nostdin','-filter_complex_threads','2']
 filters=[]; streams=[];idx=0
 def inp(options,name):
  nonlocal idx
  args.extend([*options,'-threads','1','-i',name]);idx+=1
  return idx-1
 def write(item,name):
  with open(path/name,'wb') as out:shutil.copyfileobj(item.file,out)
 for k,(s,file,sec) in enumerate(zip(scenes,files,seconds)):
  name=f's{k}'
  aud=False
  speed=float(s.get('speed',1))
  if speed not in (.5,.75,1,1.25,1.5,2):raise ValueError()
  if s.get('video'):
   write(file,name)
   metadata=json.loads(call(['ffprobe','-v','error',*allowed,'-show_streams','-show_format','-of','json',name],path))
   start=max(0,float(s.get('start',0)))
   if start>=float(metadata['format']['duration']):raise ValueError()
   aud=any(x['codec_type']=='audio' for x in metadata['streams'])
   src=inp([*allowed,'-ss',str(start),'-t',str(sec*speed)],name)
   vf=f'setpts=(PTS-STARTPTS)/{speed},fps={fps},scale={w}:{h}:force_original_aspect_ratio=increase,crop={w}:{h},tpad=stop_mode=clone:stop_duration={sec},trim=duration={sec}'
  else:
   with Image.open(file.file,formats=[x for x in ['JPEG','PNG','HEIF','WEBP','GIF','AVIF'] if x in Image.OPEN]) as im:
    frame=ImageOps.fit(ImageOps.exif_transpose(im).convert('RGB'),(w,h),centering=(max(0,min(1,float(s.get("focus",50))/100)),.5))
    frame.save(path/(name+'.png'))
   src=inp([],name+'.png')
   z=f'1+0.13*on/{sec*fps}' if s.get('zoom') else '1'
   vf=f"zoompan=z='{z}':x='iw/2-iw/zoom/2':y='ih/2-ih/zoom/2':d={sec*fps}:s={w}x{h}:fps={fps}"
  filters.append(f'[{src}:v]{vf},setsar=1,setpts=PTS-STARTPTS,format=yuv420p[m{k}]')
  caption=s.get('caption','').strip()[:120]
  cues=s.get('cues') or []
  if cues and not caption:
   if not isinstance(cues,list) or len(cues)>40:raise ValueError('cues')
   current=f'm{k}'
   for j,cue in enumerate(cues):
    a,b=float(cue['start']),float(cue['end'])
    if not 0<=a<b<=sec or not isinstance(cue['text'],str) or len(cue['text'])>120:raise ValueError('cue')
    sub=f'cap{k}_{j}.png'
    subtitle(cue['text'],w,h,path/sub)
    ci=inp([],sub)
    output=f'cue{k}_{j}'
    filters.append(f"[{current}][{ci}:v]overlay=0:0:enable='gte(t,{a})*lt(t,{b})'[{output}]")
    current=output
   filters.append(f'[{current}]null[v{k}]')
  elif caption:
   sub=f'cap{k}.png'
   subtitle(caption,w,h,path/sub)
   ci=inp([],sub)
   filters.append(f'[m{k}][{ci}:v]overlay=0:0[v{k}]')
  else:filters.append(f'[m{k}]null[v{k}]')
  af=f'[{src}:a]aresample=48000,atempo={speed},apad' if aud else f"[{inp(['-f','lavfi','-t',str(sec)],'anullsrc=r=48000:cl=stereo')}:a]anull"
  filters.append(f'{af},aformat=sample_fmts=fltp:channel_layouts=stereo,atrim=duration={sec},asetpts=PTS-STARTPTS[a{k}]')
  streams.append(f'[v{k}][a{k}]')
 filters.append(''.join(streams)+f'concat=n={len(scenes)}:v=1:a=1[video][original]')
 mix=['[original]']
 for track,volume in [('audio',gain('dialogue',1)),('music',gain('musicGain',.18))]:
  if track not in form:continue
  write(form[track],track)
  si=inp([*allowed,'-t',str(total)],track)
  if track=='audio':
   filters.append('[original]anullsink');mix.clear()
  filters.append(f'[{si}:a]aresample=48000,volume={volume},apad,atrim=duration={total},asetpts=PTS-STARTPTS[{track}]')
  mix.append(f'[{track}]')
 if 'music' in form and 'audio' in form:
  filters.extend(['[audio]asplit=2[speech][key]','[music][key]sidechaincompress=threshold=0.03:ratio=6:attack=20:release=350[duck]'])
  mix=['[speech]','[duck]']
 if cfg.get('effect') in ('ding','pop'):
  with wave.open(str(path/'fx.wav'),'wb') as out:
   out.setparams((1,2,48000,0,'NONE',''))
   for sec in seconds:
    samples=(sfx.pop if cfg['effect']=='pop' else sfx.ding)(.14*gain("effects",1))[:sec*48000]
    out.writeframes((samples*32767).astype('<i2').tobytes()+bytes((sec*48000-len(samples))*2))
  mix.append(f"[{inp([], 'fx.wav')}:a]")
 filters.append(''.join(mix)+f'amix=inputs={len(mix)}:normalize=0,alimiter=limit=0.94:level=0:latency=1[sound]')
 call([*args,'-filter_complex',';'.join(filters),'-map','[video]','-map','[sound]','-t',str(total),'-c:v','libx264','-profile:v','baseline','-level:v',level,'-threads','2','-preset','veryfast','-crf',str(crf),'-maxrate',f'{rate}M','-bufsize',f'{2*rate}M','-pix_fmt','yuv420p','-c:a','aac','-b:a','160k','-ac','2','-movflags','+faststart','out.mp4'],path)
 return (path/'out.mp4').read_bytes()
