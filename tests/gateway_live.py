import httpx
c=httpx.Client(base_url='http://127.0.0.1:3000',headers={'x-studio':'1'},timeout=170)
s=c.get('/api/status').raise_for_status().json()
assert s['models']==[['err-qwen'],[],['err-piper']]
assert isinstance(c.get('/jobs').json(),list)
assert c.get('/api/router/status').json()['models']==['err-qwen']
for task,model,text in [('speech','err-piper','Сәлем, достар! Көл қандай әдемі!'),('image','none','Star'),('script','err-qwen','Сказка про лисёнка и комету в небе')]:
    r=c.post('/api/'+task,json=dict(model=model,text=text))
    print(task,r.status_code,len(r.content),r.headers['content-type'],flush=True)
    if task=='speech':
        assert r.content.startswith(b'RIFF')
    elif task=='image':
        assert r.status_code==403
    else:
        assert len(r.json()['text'])>40
        print(r.json()['text'][:130])
