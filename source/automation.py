"""Opt-in scheduled text jobs, atomic dispatch, no publishing."""
import time,uuid,json
from contextlib import closing
from fastapi import APIRouter,HTTPException
from pydantic import BaseModel,Field
from studio_ops import connect,project,Job,PROMPTS
from free_router import Router
api=APIRouter(prefix='/api/automation')
class Schedule(BaseModel):
 job:Job
 due_epoch:int=Field(gt=0,le=4102444800)
 interval_seconds:int=Field(default=0,ge=0,le=31536000)
def db():
 c=connect();c.execute('CREATE TABLE IF NOT EXISTS schedules(id TEXT PRIMARY KEY, project TEXT, payload TEXT, due INTEGER, interval INTEGER, state TEXT)');return c
@api.post('/{p}/schedules')
def create(p:str,s:Schedule):
 r=Router()
 if s.job.kind not in PROMPTS or (s.interval_seconds and s.interval_seconds<3600):raise HTTPException(422)
 if not r.accepts_chat(s.job.model):raise HTTPException(503,'Approved model required')
 i=uuid.uuid4().hex
 with closing(db()) as c,c:
  project(c,p);c.execute('INSERT INTO schedules VALUES(?,?,?,?,?,?)',(i,p,s.job.model_dump_json(),s.due_epoch,s.interval_seconds,'active'))
 return {'id':i,'state':'active'}
@api.get('/{p}/schedules')
def listing(p:str):
 with closing(db()) as c:
  project(c,p);return [dict(r) for r in c.execute('SELECT id,due,interval,state FROM schedules WHERE project=?',(p,))]
@api.post('/schedules/{i}/cancel')
def cancel(i:str):
 with closing(db()) as c,c:
  if not c.execute("UPDATE schedules SET state='cancelled' WHERE id=? AND state='active'",(i,)).rowcount:raise HTTPException(409)
 return {'state':'cancelled'}
def dispatch(now=None):
 now=int(time.time() if now is None else now);router=Router()
 if not router.enabled:return 0
 approved=set(router.status()['models'][0] if router.discover_free else router.models)
 if not approved:return 0
 with closing(db()) as c,c:
  c.execute('BEGIN IMMEDIATE');count=c.execute("SELECT count(*) FROM jobs WHERE state IN ('queued','running')").fetchone()[0];n=0
  for r in c.execute("SELECT * FROM schedules WHERE state='active' AND due<=? ORDER BY due LIMIT 10",(now,)).fetchall():
   if count+n>=10:break
   j=Job.model_validate_json(r['payload'])
   if j.model not in approved or j.kind not in PROMPTS:continue
   c.execute('INSERT INTO jobs VALUES(?,?,?,?,?,?,?)',(uuid.uuid4().hex,r['project'],j.kind,r['payload'],'queued','',now));n+=1
   if r['interval']:c.execute('UPDATE schedules SET due=? WHERE id=?',(now+r['interval'],r['id']))
   else:c.execute("UPDATE schedules SET state='dispatched' WHERE id=?",(r['id'],))
  return n
