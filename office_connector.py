"""Authenticated ERR AI Office -> Studio queue. No publishing; worker is explicit opt-in."""
import json, os, secrets, sqlite3, threading, time, uuid
from contextlib import closing, contextmanager
from pathlib import Path
from typing import Literal
from fastapi import APIRouter, Depends, Header, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field, model_validator

api=APIRouter(prefix='/api/office',tags=['office-connector'])
ROOT=Path(os.environ.get('STUDIO_DATA') or 'data')
DB=ROOT/'office_jobs.sqlite3'
RESULTS=ROOT/'office_results'
stop_worker=threading.Event()

class Scene(BaseModel):
    visual:str=Field(min_length=1,max_length=950)
    narration:str=Field(min_length=1,max_length=1000)
    sec:int=Field(ge=1,le=120)

class VideoJob(BaseModel):
    project:str=Field(min_length=1,max_length=80)
    type:Literal['video']='video'
    language:Literal['kk','ru','en']='kk'
    ratio:Literal['16:9','9:16','1:1']='9:16'
    resolution:Literal['720p','1080p']='720p'
    voice:Literal['Kore','Puck','Charon','Zephyr']='Kore'
    script:str=Field(min_length=1,max_length=10000)
    scenes:list[Scene]=Field(min_length=1,max_length=12)
    publish:bool=False
    @model_validator(mode='after')
    def safe(self):
        if self.publish: raise ValueError('automatic publishing is prohibited')
        if sum(s.sec for s in self.scenes)>300: raise ValueError('video duration exceeds 300 seconds')
        return self

def configured_token():
    value=os.environ.get('ERR_OFFICE_CONNECTOR_TOKEN','')
    return value if len(value)>=32 else ''

def request_authorized(value):
    token=configured_token()
    return bool(token and value and secrets.compare_digest(value,token))

def require_token(x_err_office_token:str=Header(default='',alias='X-ERR-Office-Token')):
    if not configured_token(): raise HTTPException(503,'office_connector_disabled')
    if not request_authorized(x_err_office_token): raise HTTPException(403,'office_token_denied')

@contextmanager
def db():
    DB.parent.mkdir(parents=True,exist_ok=True)
    with closing(sqlite3.connect(DB,timeout=10)) as c:
        c.row_factory=sqlite3.Row
        with c:
            c.execute("""create table if not exists office_jobs(
                id text primary key, created integer, updated integer, status text,
                project text, payload text, message text)""")
            yield c

def worker_enabled():
    return os.environ.get('ERR_OFFICE_CONNECTOR_WORKER')=='1' and bool(configured_token())

@api.get('/status')
def connector_status(_:None=Depends(require_token)):
    return {'enabled':True,'mode':'worker' if worker_enabled() else 'intake_only','publishing':False,'max_active':4}

@api.post('/jobs',status_code=202)
def create_job(job:VideoJob,_:None=Depends(require_token)):
    now=int(time.time()); ident=uuid.uuid4().hex
    with db() as c:
        active=c.execute("select count(*) from office_jobs where status in ('accepted','running')").fetchone()[0]
        if active>=4: raise HTTPException(429,'studio_queue_full')
        c.execute('insert into office_jobs values(?,?,?,?,?,?,?)',
            (ident,now,now,'accepted',job.project,job.model_dump_json(),'Waiting for Studio worker'))
    return {'id':ident,'status':'accepted','mode':'worker' if worker_enabled() else 'intake_only'}

def valid_id(ident):
    return len(ident)==32 and all(c in '0123456789abcdef' for c in ident)

@api.get('/jobs/{ident}')
def get_job(ident:str,_:None=Depends(require_token)):
    if not valid_id(ident): raise HTTPException(404)
    with db() as c: row=c.execute('select id,created,updated,status,project,message from office_jobs where id=?',(ident,)).fetchone()
    if not row: raise HTTPException(404)
    return dict(row)

@api.post('/jobs/{ident}/cancel')
def cancel_job(ident:str,_:None=Depends(require_token)):
    if not valid_id(ident): raise HTTPException(404)
    with db() as c:
        row=c.execute('select status from office_jobs where id=?',(ident,)).fetchone()
        if not row: raise HTTPException(404)
        if row[0] not in ('accepted','running'): raise HTTPException(409,'job_not_cancellable')
        c.execute("update office_jobs set status='cancelled',updated=?,message='Cancelled by owner' where id=?",(int(time.time()),ident))
    return {'id':ident,'status':'cancelled'}

@api.get('/jobs/{ident}/result/{name}')
def result_file(ident:str,name:str,_:None=Depends(require_token)):
    if not valid_id(ident) or name not in ('video.mp4','subtitles.srt','subtitles.vtt','manifest.json'):
        raise HTTPException(404)
    with db() as c: row=c.execute('select status from office_jobs where id=?',(ident,)).fetchone()
    path=RESULTS/ident/name
    if not row or row[0]!='done' or not path.is_file(): raise HTTPException(404)
    media={'video.mp4':'video/mp4','subtitles.srt':'application/x-subrip','subtitles.vtt':'text/vtt','manifest.json':'application/json'}[name]
    return FileResponse(path,media_type=media,headers={'Cache-Control':'private, no-store'})

def production_processor(payload,folder,progress):
    from office_production import produce
    try:
        from shared_core.studio_slot import studio_slot
    except ImportError:
        return produce(payload,folder,progress)
    with studio_slot():
        return produce(payload,folder,progress)

def process_one(processor=None):
    processor=processor or production_processor
    with db() as c:
        row=c.execute("select id,payload from office_jobs where status='accepted' order by created limit 1").fetchone()
        if not row: return False
        ident=row['id']
        c.execute("update office_jobs set status='running',updated=?,message='Starting production' where id=?",(int(time.time()),ident))
    folder=RESULTS/ident
    def progress(stage,n,total):
        with db() as c:
            state=c.execute('select status from office_jobs where id=?',(ident,)).fetchone()
            if not state or state[0]=='cancelled': raise InterruptedError()
            c.execute('update office_jobs set updated=?,message=? where id=?',(int(time.time()),f'{stage} {n}/{total}',ident))
    try:
        manifest=processor(json.loads(row['payload']),folder,progress)
        with db() as c:
            c.execute("update office_jobs set status='done',updated=?,message=? where id=? and status='running'",
                      (int(time.time()),json.dumps(manifest,ensure_ascii=False),ident))
    except InterruptedError:
        pass
    except Exception as exc:
        with db() as c:
            c.execute("update office_jobs set status='failed',updated=?,message=? where id=? and status='running'",
                      (int(time.time()),'Production error: '+type(exc).__name__,ident))
    return True

def runloop():
    while not stop_worker.is_set():
        if not process_one(): stop_worker.wait(3)

def start():
    if not worker_enabled(): return False
    stop_worker.clear()
    threading.Thread(target=runloop,daemon=True,name='office-studio-worker').start()
    return True
