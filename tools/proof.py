import json,sys,subprocess as sp,hashlib
from pathlib import Path as P
import numpy as np
from playwright.sync_api import sync_playwright
from lemo import sfx
d=P('checks/title')
def run(*args,**kw):return sp.run(args,check=True,**kw)
(d/'index.html').write_bytes(run('tools/offline','node','tools/motion/title.cjs',stdout=sp.PIPE,stderr=open('checks/react.json','w')).stdout)
lint=run('tools/offline','node','tools/motion/node_modules/hyperframes/bin/hyperframes.mjs','lint',str(d),'--json',stdout=sp.PIPE).stdout
assert json.loads(lint)['ok']
P('checks/lint.json').write_bytes(lint)
audio=np.zeros(3*48000,dtype='<f4')
tone=sfx.ding(v=.19)[:72000]
tone[-2400:]*=np.linspace(1,0,2400)
audio[72000:72000+len(tone)]=tone
assert .01<abs(audio).max()<1 and np.isfinite(audio).all()
(d/'tone.raw').write_bytes(audio.tobytes())
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True)
 page=b.new_page(viewport={'width':1080,'height':1920},offline=True)
 page.add_script_tag(content=(d/"gsap.min.js").read_text())
 page.set_content((d/"index.html").read_text().replace('<script src="gsap.min.js"></script>',""))
 widths=[]
 for size in [80,100,120]:
  widths.append(page.eval_on_selector('h1',"""(el,size)=>{el.style.fontSize=size+'px';return el.offsetHeight}""",size))
 assert widths[2]<170 and widths[0]<widths[1]<widths[2],widths
 page.eval_on_selector('h1',"(e)=>e.style.fontSize=''")
 def frame(n):
  page.evaluate('n=>{window.__timelines.main.seek(n/24)}',n)
  return page.screenshot(type='jpeg',quality=94)
 a,m,z=map(frame,[0,36,71])
 assert a==frame(0) and len({a,m,z})==3
 with sp.Popen(['ffmpeg','-loglevel','error','-y','-f','image2pipe','-framerate','24','-vcodec','mjpeg','-i','-','-f','f32le','-ar','48000','-i',str(d/'tone.raw'),'-ac','2','-c:a','aac','-c:v','libx264','-threads','3','-pix_fmt','yuv420p','-movflags','+faststart',str(d/'test.mp4')],stdin=sp.PIPE) as enc:
  for i in range(72):enc.stdin.write(frame(i))
  enc.stdin.close()
  assert enc.wait()==0
 b.close()
run('ffmpeg','-v','error','-xerror','-i',str(d/'test.mp4'),'-f','null','-')
print(widths,hashlib.sha256((d/'test.mp4').read_bytes()).hexdigest())
