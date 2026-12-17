"""Local-only real encode matrix for the editor."""
import httpx,subprocess,json,tempfile
from pathlib import Path
src=Path('public/short.mp4').read_bytes()
audio=Path('data/second/audio.wav').read_bytes()
with tempfile.TemporaryDirectory() as d:
 for w,h,fps in [(1080,1920,60),(1920,1080,25),(2160,3840,24),(3840,2160,30)]:
  cfg=dict(ratio='16:9' if w>h else '9:16',resolution='2160p' if max(w,h)>2000 else '1080p',fps=fps,quality=21,mbps=8,scenes=[dict(sec=1,start=0,video=True,speed=1.5,caption='Көл')])
  f={'scene':('clip.mp4',src),'audio':('a.wav',audio),'music':('m.wav',audio)}
  r=httpx.post('http://127.0.0.1:3000/render',headers={'x-studio':'1'},files=f,data={'config':json.dumps(cfg)},timeout=150)
  r.raise_for_status()
  file=Path(d)/'clip.mp4';file.write_bytes(r.content)
  v,a=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',file]))['streams']
  print(v['width'],v['height'],v['nb_frames'],a['codec_name'],flush=True)
  assert (v['width'],v['height'],int(v['nb_frames']),a['codec_name'])==(w,h,fps,'aac')
