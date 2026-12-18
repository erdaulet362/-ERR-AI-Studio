"""Local durable project metadata and production task tracking. No external actions."""
import os, sqlite3, json, uuid, time
from pathlib import Path
from contextlib import closing
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field
api=APIRouter(prefix='/api/studio')
def db():
 p=Path(os.getenv('STUDIO_DB','data/studio.sqlite3')); p.parent.mkdir(parents=True,exist_ok=True)
 c=sqlite3.connect(p); c.row_factory=sqlite3.Row
 c.execute('CREATE TABLE IF NOT EXISTS projects(id TEXT PRIMARY KEY, payload TEXT NOT NULL, updated REAL NOT NULL)')
 c.execute('CREATE TABLE IF NOT EXISTS tasks(id TEXT PRIMARY KEY, project TEXT NOT NULL, stage TEXT NOT NULL, state TEXT NOT NULL, updated REAL NOT NULL)')
 return c
class Project(BaseModel):
 title:str=Field(min_length=1,max_length=200)
 idea:str=Field(default='',max_length=12000)
 language:str=Field(default='kk',pattern='^(kk|ru|en)$')
 characters:list[dict]=Field(default_factory=list,max_length=30)
 scenes:list[dict]=Field(default_factory=list,max_length=100)
 rights:str=Field(default='',max_length=12000)
class Task(BaseModel):
 stage:str=Field(pattern='^(research|script|characters|voice|animation|lip_sync|render|quality|publish_review|analytics)$')
@api.post('/projects')
def create(p:Project):
 i=uuid.uuid4().hex
 with closing(db()) as c,c:c.execute('INSERT INTO projects VALUES(?,?,?)',(i,p.model_dump_json(),time.time()))
 return {'id':i,**p.model_dump()}
@api.get('/projects')
def projects():
 with closing(db()) as c,c:return [{'id':r['id'],**json.loads(r['payload'])} for r in c.execute('SELECT * FROM projects ORDER BY updated DESC')]
@api.put('/projects/{i}')
def update(i:str,p:Project):
 with closing(db()) as c,c:
  if not c.execute('UPDATE projects SET payload=?,updated=? WHERE id=?',(p.model_dump_json(),time.time(),i)).rowcount:raise HTTPException(404)
 return {'id':i,**p.model_dump()}
@api.post('/projects/{i}/tasks')
def task(i:str,t:Task):
 j=uuid.uuid4().hex
 with closing(db()) as c,c:
  if not c.execute('SELECT 1 FROM projects WHERE id=?',(i,)).fetchone():raise HTTPException(404)
  c.execute('INSERT INTO tasks VALUES(?,?,?,?,?)',(j,i,t.stage,'planned',time.time()))
 return {'id':j,'state':'planned','stage':t.stage}
@api.get('/projects/{i}/tasks')
def tasks(i:str):
 with closing(db()) as c,c:return [dict(r) for r in c.execute('SELECT * FROM tasks WHERE project=? ORDER BY updated',(i,))]
@api.post('/tasks/{i}/cancel')
def cancel(i:str):
 with closing(db()) as c,c:
  if not c.execute("UPDATE tasks SET state='cancelled',updated=? WHERE id=? AND state='planned'",(time.time(),i)).rowcount:raise HTTPException(409)
 return {'state':'cancelled'}
@api.get('/capabilities')
def capabilities():
 return {'project_storage':'implemented','task_registry':'implemented','background_worker':'planned','lip_sync':'blocked_no_provider','character_generation':'blocked_no_provider','cloud_gpu':'blocked_no_provider','publishing':'not_connected','paid_operations':'disabled_by_policy'}
