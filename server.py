import hmac, os, sys, io, wave, json, base64, subprocess, threading, shutil, tempfile
from pathlib import Path
sys.path.insert(0,'vendor')
from fastapi import FastAPI, HTTPException, Request, Response
from fastapi.staticfiles import StaticFiles
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
import httpx as requests
import uvicorn
app=FastAPI(docs_url=None,redoc_url=None,openapi_url=None)
from free_router import Router
router=Router()
remote=router.enabled
voice=None
lock=threading.Lock()
def caps():
 return dict(local=Path('models/qwen.gguf').exists() and Path('models/qwen.gguf').stat().st_size==1282439584 and bool(shutil.which('node')),piper=Path('models/kk_KZ-issai-high.onnx.json').exists() and Path('models/kk_KZ-issai-high.onnx').exists(),remote=remote,video=bool(shutil.which('ffmpeg') and shutil.which('ffprobe')))
@app.middleware('http')
async def guard(req:Request,call_next):
 password=os.getenv('STUDIO_PASSWORD','')
 if password:
  expected='Basic '+base64.b64encode(('studio:'+password).encode()).decode()
  if not hmac.compare_digest(req.headers.get('authorization',''),expected):
   return Response(status_code=401,headers={'WWW-Authenticate':'Basic realm="ERR Studio"'})
 try:length=int(req.headers.get('content-length','0'))
 except ValueError:return Response(status_code=400)
 if req.method in ('POST','PUT','PATCH','DELETE') and (req.headers.get('x-studio')!='1' or length<0 or length>105000000):
  return Response(status_code=413)
 r=await call_next(req)
 r.headers['X-Frame-Options']='DENY'
 r.headers['Permissions-Policy']='camera=(), microphone=(), geolocation=()'
 r.headers['X-Content-Type-Options']='nosniff'
 r.headers['Referrer-Policy']='no-referrer'
 r.headers['Content-Security-Policy']="default-src 'self'; connect-src 'self' https://api.github.com; img-src 'self' blob: data:; media-src 'self' blob:; style-src 'self' 'unsafe-inline'; object-src 'none'; base-uri 'none'"
 if req.url.path.startswith('/api/'):r.headers['Cache-Control']='no-store'
 return r
@app.get('/api/status')
def status():return caps()
@app.post('/research')
def research(data:dict):
 from research import repos
 try:return repos(str(data['query'])[:100])
 except Exception:raise HTTPException(502) from None
class Job(BaseModel):
 mode:str='script'

 text:str=Field(min_length=1,max_length=2500)
 model:str=Field(default='',max_length=150)
 lang:str='ru'
 speaker:int=Field(default=3,ge=0,le=5)
 voice:str=Field(default='',max_length=100)
@app.get('/api/router/status')
def router_status():return router.status()
def gateway(path,**data):return router.request(path,**data)
@app.post('/api/{task}')
def run(task:str,j:Job):
 global voice
 if not lock.acquire(False):raise HTTPException(429)
 try:
  if task=='speech':
   if j.model:
    r=gateway('audio/speech',model=j.model,voice=j.voice,input=j.text,response_format='mp3')
    if not r.headers.get('Content-Type','').startswith('audio/'):raise HTTPException(502)
    return Response(r.content,media_type='audio/mpeg')
   from piper_tts import PiperVoice,SynthesisConfig
   if not voice:voice=PiperVoice.load('models/kk_KZ-issai-high.onnx')
   b=io.BytesIO()
   with wave.open(b,'wb') as f:voice.synthesize_wav(j.text,f,SynthesisConfig(speaker_id=j.speaker))
   return Response(b.getvalue(),media_type='audio/wav')
  if task=='script':
   system='Write only a short video script, three vivid scenes with one short line of narration each. Under 100 words. Write entirely in '+{'kk':'Kazakh (қазақ тілінде).','en':'English.'}.get(j.lang,'Russian (на русском языке).')
   if j.mode!='script':
    task_prompt={'hook':'Give 3 original strong opening lines for a short video on the topic. No clichés.',
     'ideas':'Suggest 3 original video ideas. Each gets one sentence and a visual twist.',
     'meta':'Suggest two titles, a short description and four relevant hashtags.',
     'director':'Make a three shot storyboard. For each shot describe camera movement, lighting, emotion and action.',
     'translate':'Translate the supplied text faithfully. Output only the translation.'}[j.mode]
    system=task_prompt+' In '+{'kk':'Kazakh','ru':'Russian','en':'English'}[j.lang]+' only. Be concise, under 110 words.'
   if j.model:
    text=gateway('chat/completions',model=j.model,messages=[dict(role='system',content=system),dict(role='user',content=j.text)]) .json()['choices'][0]['message']['content']
   else:
    output=subprocess.run(['node','llm.mjs'],env={'PATH':os.environ['PATH'],'HOME':os.environ['HOME']},input=json.dumps(dict(system=system,prompt=j.text)),capture_output=True,text=True,check=True,timeout=145)
    text=json.loads(output.stdout.strip().splitlines()[-1])['result']
   if not text.strip():raise HTTPException(502)
   return {'text':text}
  if task=='image' and j.model:
   from PIL import Image
   data=gateway('images/generations',model=j.model,prompt=j.text,n=1,response_format='b64_json').json()['data'][0]
   img=Image.open(io.BytesIO(base64.b64decode(data['b64_json'])))
   b=io.BytesIO()
   img.save(b,'PNG')
   return Response(b.getvalue(),media_type='image/png')
  raise HTTPException(400)
 except HTTPException: raise
 except Exception:raise HTTPException(502) from None
 finally:lock.release()

@app.post('/render')
async def render(req:Request):
 from starlette.concurrency import run_in_threadpool
 from video import build
 if not lock.acquire(False):raise HTTPException(429)
 try:
  async with req.form(max_files=14) as form:
   with tempfile.TemporaryDirectory() as path:
    data=await run_in_threadpool(build,form,Path(path))
    return Response(data,media_type='video/mp4',headers={'Cache-Control':'no-store'})
 except Exception:raise HTTPException(422) from None
 finally:lock.release()
from foundation import api as foundation_api
app.include_router(foundation_api)
from studio_ops import api as ops_api, start as start_worker, stop as stop_worker
app.include_router(ops_api)
from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app):
    start_worker()
    try:
        yield
    finally:
        stop_worker.set()

app.router.lifespan_context = lifespan
from planning import api as planning_api
app.include_router(planning_api)
from media_tools import api as media_api
app.include_router(media_api)
from master_tools import api as master_api
app.include_router(master_api)
from automation import api as automation_api
app.include_router(automation_api)
from clipper_api import api as clipper_api
app.include_router(clipper_api)
app.mount('/', StaticFiles(directory='public',html=True))
if __name__=='__main__' and os.getenv('STUDIO_HOST','127.0.0.1') not in ('127.0.0.1','localhost','::1') and not os.getenv('STUDIO_PASSWORD'):raise SystemExit('Set STUDIO_PASSWORD and configure HTTPS before external access')
if __name__=='__main__':uvicorn.run(app,host=os.getenv('STUDIO_HOST','127.0.0.1'),port=int(os.getenv('PORT','3000')),access_log=False)
