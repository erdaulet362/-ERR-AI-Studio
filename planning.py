"""Local planning and analytics; no external publication or provider calls."""
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
from contextlib import closing
from studio_ops import connect, project
from statistics import median
import json, time, uuid
api=APIRouter(prefix='/api/planning')
STAGES=['research','script','characters','voice','animation','lip_sync','render','quality','publish_review','analytics']
class Plan(BaseModel):
 mode:str=Field(default='manual',pattern='^(manual|semi|full)$')
@api.post('/{p}/pipeline')
def pipeline(p:str,plan:Plan):
 with closing(connect()) as c,c:
  c.execute('BEGIN IMMEDIATE');project(c,p)
  if c.execute("SELECT 1 FROM tasks WHERE project=? AND state='planned'",(p,)).fetchone():raise HTTPException(409,'Existing plan')
  for stage in STAGES:c.execute('INSERT INTO tasks VALUES(?,?,?,?,?)',(uuid.uuid4().hex,p,stage,'planned',time.time()))
  c.execute('INSERT INTO records VALUES(?,?,?,?,?)',(uuid.uuid4().hex,p,'calendar',json.dumps({'mode':plan.mode,'execution':'manual approval; external stages not connected'}),time.time()))
 return {'stages':STAGES,'mode':plan.mode,'automatic_execution':False}
class Metrics(BaseModel):
 previous_views:list[int]=Field(min_length=1,max_length=20)
 current_views:int=Field(ge=0)
@api.post('/metrics/compare')
def compare(m:Metrics):
 if any(v<0 for v in m.previous_views):raise HTTPException(422)
 baseline=median(m.previous_views);ratio=m.current_views/baseline if baseline else None
 return {'median':baseline,'ratio':ratio,'classification':('insufficient baseline' if ratio is None else 'exceptional' if ratio>=10 else 'strong' if ratio>=5 else 'hit' if ratio>=3 else 'normal'),'source':'user supplied views; heuristic, not platform ranking'}
