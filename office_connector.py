"""Authenticated ERR AI Office -> Studio job intake. Intake only; no generation or publishing."""
import json, os, secrets, sqlite3, time, uuid
from contextlib import closing, contextmanager
from pathlib import Path
from typing import Literal
from fastapi import APIRouter, Header, HTTPException
from pydantic import BaseModel, Field, model_validator

api=APIRouter(prefix='/api/office',tags=['office-connector'])
DB=Path(os.environ.get('STUDIO_DATA') or 'data')/'office_jobs.sqlite3'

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

@api.get('/status')
def connector_status(_:None=require_token):
    return {'enabled':True,'mode':'intake_only','publishing':False,'max_active':4}

@api.post('/jobs',status_code=202)
def create_job(job:VideoJob,_:None=require_token):
    now=int(time.time()); ident=uuid.uuid4().hex
    with db() as c:
        active=c.execute("select count(*) from office_jobs where status in ('accepted','running')").fetchone()[0]
        if active>=4: raise HTTPException(429,'studio_queue_full')
        c.execute('insert into office_jobs values(?,?,?,?,?,?,?)',
            (ident,now,now,'accepted',job.project,job.model_dump_json(),'Waiting for Studio worker'))
    return {'id':ident,'status':'accepted','mode':'intake_only'}

@api.get('/jobs/{ident}')
def get_job(ident:str,_:None=require_token):
    if len(ident)!=32 or any(c not in '0123456789abcdef' for c in ident): raise HTTPException(404)
    with db() as c: row=c.execute('select id,created,updated,status,project,message from office_jobs where id=?',(ident,)).fetchone()
    if not row: raise HTTPException(404)
    return dict(row)

@api.post('/jobs/{ident}/cancel')
def cancel_job(ident:str,_:None=require_token):
    if len(ident)!=32 or any(c not in '0123456789abcdef' for c in ident): raise HTTPException(404)
    with db() as c:
        row=c.execute('select status from office_jobs where id=?',(ident,)).fetchone()
        if not row: raise HTTPException(404)
        if row[0] not in ('accepted','running'): raise HTTPException(409,'job_not_cancellable')
        c.execute("update office_jobs set status='cancelled',updated=?,message='Cancelled by owner' where id=?",(int(time.time()),ident))
    return {'id':ident,'status':'cancelled'}
