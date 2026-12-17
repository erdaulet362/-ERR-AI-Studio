"""Local production utilities: no network, paid calls or publication."""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from contextlib import closing
from studio_ops import connect, project
import json, time, uuid
api=APIRouter(prefix='/api/master')
class Cue(BaseModel):
 start_ms:int=Field(ge=0,le=86400000)
 end_ms:int=Field(gt=0,le=86400000)
 text:str=Field(min_length=1,max_length=500)
class Captions(BaseModel):
 cues:list[Cue]=Field(min_length=1,max_length=1000)
def stamp(ms):
 s,ms=divmod(ms,1000); m,s=divmod(s,60); h,m=divmod(m,60)
 return f'{h:02}:{m:02}:{s:02},{ms:03}'
@api.post('/subtitles')
def subtitles(data:Captions):
 last=0; blocks=[]
 for i,c in enumerate(data.cues,1):
  if c.start_ms<last or c.end_ms<=c.start_ms or not c.text.strip():raise HTTPException(422,'Invalid or overlapping cue')
  blocks.append(f'{i}\n{stamp(c.start_ms)} --> {stamp(c.end_ms)}\n{c.text.strip()}');last=c.end_ms
 return {'srt':'\n\n'.join(blocks)+'\n','duration_ms':last}
class Review(BaseModel):
 original:bool=False
 rights_confirmed:bool=False
 audio_checked:bool=False
 captions_checked:bool=False
 visual_checked:bool=False
@api.post('/{p}/review')
def review(p:str,r:Review):
 checks=r.model_dump(); missing=[k for k,v in checks.items() if not v]
 result={'checks':checks,'missing':missing,'ready_for_manual_review':not missing,'source':'user declarations, not automated media inspection','published':False}
 with closing(connect()) as c,c:
  project(c,p);c.execute('INSERT INTO records VALUES(?,?,?,?,?)',(uuid.uuid4().hex,p,'reviews',json.dumps(result),time.time()))
 return result
class Schedule(BaseModel):
 title:str=Field(min_length=1,max_length=200)
 due_epoch:int=Field(gt=0,le=4102444800)
@api.post('/{p}/schedule')
def schedule(p:str,s:Schedule):
 with closing(connect()) as c,c:
  project(c,p);i=uuid.uuid4().hex;c.execute('INSERT INTO records VALUES(?,?,?,?,?)',(i,p,'calendar',json.dumps(s.model_dump()),time.time()))
 return {'id':i,'scheduled_execution':False}
@api.get('/{p}/due')
def due(p:str):
 with closing(connect()) as c:
  project(c,p); items=[]
  for row in c.execute("SELECT id,payload FROM records WHERE project=? AND kind='calendar'",(p,)):
   v=json.loads(row['payload']); t=v.get('due_epoch')
   if isinstance(t,int) and t<=time.time():items.append({'id':row['id'],**v})
 return {'due':items,'automatic_execution':False}
