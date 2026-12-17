import httpx,time,sys,os
c=httpx.Client(base_url=os.getenv("STUDIO_TEST_URL","http://127.0.0.1:3000"),headers={'x-studio':'1'},timeout=180)
s=c.get('/jobs/template').raise_for_status().json()
def add():
    return c.post('/jobs',json=s).raise_for_status().json()['id']
a=add()
b=add()
def act(uid,op):
    res=c.post(f'/jobs/{uid}/{op}').raise_for_status().json()
    print(op,res,flush=True)
    return res['state']
assert act(a,'pause') in ('held','paused')
assert act(b,'cancel')=='cancelled'
assert act(a,'resume') in ('queued','running')
for k in range(210):
    j=next(x for x in c.get('/jobs').json() if x['id']==a)
    if j['state']=='done':break
    assert j['state']!='failed'
    if k%10==0:print(j['stage'],j['progress'],flush=True)
    time.sleep(1)
assert j['state']=='done'
for f in ['story.mp4','story.srt','story.vtt','cover.jpg']:
    res=c.get('/jobs/'+a+'/'+f)
    print(f,res.status_code,len(res.content))
    assert res.is_success
print('passed',a)
