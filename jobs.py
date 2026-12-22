"""Single-process SQLite queue, bounded to one CPU renderer per Studio instance."""
import json, os, sqlite3, threading, time, uuid, shutil
from contextlib import closing,contextmanager
from pathlib import Path
from importlib.util import find_spec
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel,Field,model_validator
from typing import Literal
from shared_core.runtime import ResourceBlocked
from shared_core.studio_slot import studio_slot

root=Path(os.environ.get('STUDIO_DATA') or 'data')
api=APIRouter(prefix='/jobs')
condition=threading.Condition()
class Script(BaseModel):
    title:str=Field(min_length=1,max_length=22)
    names:tuple[str,str]
    voices:tuple[int,int]
    speed:float=Field(1,ge=.8,le=1.2)
    lines:list[tuple[Literal[0,1],str]]=Field(min_length=1,max_length=16)
    @model_validator(mode='after')
    def valid(self):
        if any(not 0<=v<=5 for v in self.voices) or any(not 0<len(n)<=16 for n in self.names):
            raise ValueError('cast')
        if any(not 0<len(s.strip())<=74 or any(len(w)>21 for w in s.split()) or '\n' in s for _,s in self.lines):
            raise ValueError('line')
        return self

@contextmanager
def db():
    with closing(sqlite3.connect(root/'queue.sqlite',timeout=10)) as c:
        c.row_factory=sqlite3.Row
        with c:yield c
def runloop():
    while True:
        with condition:
            with db() as c:
                item=c.execute("select * from queue where state='queued' order by rowid limit 1").fetchone()
                if item:c.execute("update queue set state='running' where id=?",(item['id'],))
            if not item:
                condition.wait(3)
                continue
        uid=item['id']
        def step(stage,n,total=0):
            with condition:
                while True:
                    with db() as c:
                        state=c.execute('select state from queue where id=?',(uid,)).fetchone()[0]
                        if state=='cancelled':raise InterruptedError()
                        if state=='running':
                            c.execute("update queue set stage=?,progress=?,total=? where id=?",(stage,n,total or len(spec['lines']),uid))
                            return
                    condition.wait(1)
        try:
            from cartoon import produce
            spec=json.loads(item['spec'])
            folder=root/uid
            folder.mkdir(exist_ok=True)
            with studio_slot():produce(spec,folder,step)
            result='done'
        except ResourceBlocked as exc:
            if str(exc)=='heavy_job_busy_or_stale_lock':
                with condition,db() as c:
                    c.execute("update queue set state='queued' where id=? and state='running'",(uid,))
                with condition:condition.wait(3)
                continue
            result='failed'
        except InterruptedError:result='cancelled'
        except Exception as exc:result='failed'
        with condition,db() as c:
            c.execute("update queue set state=? where id=? and state!='cancelled'",(result,uid))
def start():
    root.mkdir(exist_ok=True,parents=True)
    with db() as c:
        c.execute("""create table if not exists queue(id text primary key,created integer,spec text,state text,stage text,progress integer,total integer)""")
        c.execute("update queue set state=case state when 'paused' then 'held' else 'queued' end where state in ('running','paused')")
    threading.Thread(target=runloop,daemon=True).start()

@api.get('')
def history():
    with db() as c:
        return [{**dict(row),'spec':json.loads(row['spec'])} for row in c.execute("select * from queue order by rowid desc limit 60")]

@api.get('/template')
def template():return json.loads(Path('story.json').read_text())

def available():
    return bool(shutil.which('ffmpeg') and shutil.which('ffprobe') and find_spec('piper_tts')
                and Path('/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf').is_file()
                and all(Path('models/kk_KZ-issai-high.onnx'+suffix).is_file() for suffix in ('','.json')))

@api.post('')
def enqueue(script:Script):
    if not available():raise HTTPException(503)
    if shutil.disk_usage(root).free < 450*1024**2:raise HTTPException(507)
    uid=uuid.uuid4().hex
    with condition,db() as c:
        if c.execute("select count(*) from queue where state in ('running','paused','queued','held')").fetchone()[0]>=4:raise HTTPException(429)
        c.execute('insert into queue values(?,?,?,?,?,?,?)',(uid,int(time.time()),script.model_dump_json(),'queued','speech',0,len(script.lines)))
        condition.notify_all()
    return {'id':uid}

@api.post('/stop')
def stop():
    with condition,db() as c:
        c.execute("update queue set state='cancelled' where state in ('queued','paused','running','held')")
        condition.notify_all()
    return {'stopped':True}

@api.post('/{uid}/{action}')
def control(uid:str,action:str):
    with condition,db() as c:
        row=c.execute('select state from queue where id=?',(uid,)).fetchone()
        if not row:raise HTTPException(404)
        state=row[0]
        target={'pause':{'running':'paused','queued':'held'},'resume':{'paused':'running','held':'queued','failed':'queued'},'cancel':dict.fromkeys(['running','paused','held','queued'],'cancelled')}.get(action,{}).get(state)
        if not target:raise HTTPException(409)
        c.execute("update queue set state=? where id=?",(target,uid))
        condition.notify_all()
    return {'state':target}
@api.get('/{uid}/{name}')
def asset(uid:str,name:str):
    if name not in ('story.mp4','story.srt','story.vtt','cover.jpg'):raise HTTPException(404)
    with db() as c:
        if not c.execute("select id from queue where id=? and state='done'",(uid,)).fetchone():raise HTTPException(404)
    path=root/uid/name
    if not path.is_file():raise HTTPException(404)
    return FileResponse(path,headers={'Cache-Control':'private, no-store'})
