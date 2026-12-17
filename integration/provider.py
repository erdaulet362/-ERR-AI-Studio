import subprocess, json, uvicorn,os
from fastapi import FastAPI
import sys,secrets
from fastapi import Request,Response,HTTPException
sys.path.insert(0,'.')
app=FastAPI(docs_url=None,openapi_url=None)
token=os.environ.pop('LOCAL_PROVIDER')
@app.middleware('http')
async def guard(req:Request,call_next):
    if not secrets.compare_digest(req.headers.get('authorization','').encode(),('Bearer '+token).encode()):
        return Response(status_code=401)
    return await call_next(req)
@app.post('/v1/audio/speech')
def speech(data:dict):
    from voices import speak
    v=data.get('voice','3')
    if v not in list('012345'):raise HTTPException(400)
    return Response(speak(data['input'][:2500],int(v)),media_type='audio/wav')
@app.post('/v1/chat/completions')
def chat(data:dict):
    msgs=data['messages']
    raw=json.dumps(dict(prompt=msgs[-1]['content'],system=msgs[0]['content']))
    r=subprocess.run(['node','llm.mjs'],input=raw,capture_output=True,text=True,check=True,timeout=130)
    return dict(id='local',object='chat.completion',model='err-qwen',choices=[dict(index=0,finish_reason='stop',message=dict(role='assistant',content=json.loads(r.stdout.strip().splitlines()[-1])['result']))])
uvicorn.run(app,port=3312,host='127.0.0.1')
