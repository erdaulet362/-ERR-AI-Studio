import io,json,os,subprocess,tempfile,unittest,wave
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from fastapi.testclient import TestClient
from PIL import Image
import free_media,guest_studio as g,server

class GuestTests(unittest.TestCase):
    def setUp(self):
        d=tempfile.TemporaryDirectory();self.addCleanup(d.cleanup);self.root=Path(d.name)
        self.env=patch.dict(os.environ,{'STUDIO_PASSWORD':'owner-test','RENDER':'1','STUDIO_DATA':d.name,'ERR_HEAVY_LOCK':str(self.root/'lock'),'STUDIO_GUEST_FREE_CONFIRMED':'0'})
        self.env.start();self.addCleanup(self.env.stop)
        self.client=TestClient(server.app,base_url='https://testserver',headers={'x-studio':'1'})
        self.other=TestClient(server.app,base_url='https://testserver',headers={'x-studio':'1'})
        self.auth=('studio','owner-test')
    def enable(self):
        self.assertEqual(self.client.post('/api/guest/config',auth=self.auth,json={'enable':True}).status_code,403)
        r=self.client.post('/api/guest/config',auth=self.auth,json={'enable':True,'confirm_free_tier':True})
        self.assertEqual(r.status_code,200);self.assertTrue(r.json()['enabled'])
    def test_public_and_private(self):
        self.assertEqual(self.client.get('/guest').status_code,200)
        self.assertEqual(self.client.get('/guest/app.js').status_code,200)
        self.assertEqual(self.client.get('/guest/style.css').status_code,200)
        self.assertFalse(self.client.get('/guest/api/status').json()['enabled'])
        self.assertEqual(self.client.post('/guest/api/start',json={'idea':'Robot','lang':'kk'}).status_code,503)
        for path in ('/','/api/status','/api/guest/config','/jobs','/public','/guest/index.html'):
            self.assertEqual(self.client.get(path).status_code,401,path)
        self.assertEqual(self.client.post('/api/guest/config',json={'enable':True,'confirm_free_tier':True}).status_code,401)
        self.assertEqual(self.client.post('/api/free-image',json={'text':'test'}).status_code,401)
        self.assertEqual(self.client.post('/render',json={}).status_code,401)
        self.enable()
        self.assertTrue(self.other.get('/guest/api/status').json()['enabled'])
        self.assertEqual(self.other.get('/guest/api/download').status_code,404)
        self.assertEqual(self.other.post('/guest/api/next',json={}).status_code,404)
    def test_quota_and_owner_disable(self):
        self.enable()
        for client in (self.client,self.other):
            self.assertEqual(client.post('/guest/api/start',json={'idea':'Robot','lang':'kk'}).status_code,200)
            self.assertEqual(client.post('/guest/api/start',json={'idea':'Repeat','lang':'kk'}).json()['step'],0)
        third=TestClient(server.app,base_url='https://testserver',headers={'x-studio':'1'})
        self.assertEqual(third.post('/guest/api/start',json={'idea':'Third','lang':'kk'}).status_code,429)
        self.assertEqual(third.get('/guest/api/status').json()['remaining'],0)
        self.client.post('/api/guest/config',auth=self.auth,json={'enable':False})
        self.assertEqual(self.other.post('/guest/api/next',json={}).status_code,503)
    def test_full_media_and_isolation(self):
        self.enable()
        img=io.BytesIO();Image.new('RGB',(432,768),'navy').save(img,'PNG')
        wav=io.BytesIO()
        with wave.open(wav,'wb') as w:
            w.setparams((1,2,24000,0,'NONE',''));w.writeframes(b'\x01\x00'*24000)
        plan=[{'visual':'Blue cube','narration':'Сәлем!'},{'visual':'Yellow cube','narration':'Қош келдіңіз!'}]
        calls=[]
        def chat(path,data):
            calls.append(path);self.assertEqual(data['model'],g.MODEL)
            return SimpleNamespace(json=lambda:{'choices':[{'message':{'content':json.dumps(plan)}}]})
        router=SimpleNamespace(url=free_media.GOOGLE,key='mock-only',status=lambda:{'models':[[g.MODEL],[],[]],'catalog':[free_media.TTS_MODEL]},call=chat)
        with patch.object(server,'router',router),patch.object(free_media,'image',return_value=img.getvalue()) as im,patch.object(free_media,'speech',return_value=wav.getvalue()) as speech,patch.object(free_media,'_image_next',0):
            r=self.client.post('/guest/api/start',json={'idea':'Robot','lang':'kk'})
            self.assertEqual(r.status_code,200)
            self.assertIn('HttpOnly',r.headers['set-cookie']);self.assertIn('Secure',r.headers['set-cookie'])
            for i in range(6):
                r=self.client.post('/guest/api/next',json={});self.assertEqual(r.status_code,200,r.text)
                self.assertEqual(r.json()['step'],i+1)
            self.assertEqual(self.other.get('/guest/api/download').status_code,404)
            mp4=self.client.get('/guest/api/download');self.assertEqual(mp4.status_code,200)
            f=self.root/'result.mp4';f.write_bytes(mp4.content)
            streams=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',f]))['streams']
            self.assertEqual((streams[0]['width'],streams[0]['height']),(720,1280))
            self.assertAlmostEqual(float(streams[0]['duration']),8,places=1)
            self.assertEqual(streams[1]['codec_name'],'aac')
            self.assertEqual(im.call_count,2);self.assertEqual(speech.call_count,2);self.assertEqual(len(calls),1)
            self.assertEqual(self.client.post('/guest/api/next',json={}).json()['stage'],'ready')
            self.assertEqual(im.call_count,2)
    def test_quotas_reserved_before_call(self):
        self.enable()
        self.client.post('/guest/api/start',json={'idea':'Robot','lang':'kk'})
        r=SimpleNamespace(url=free_media.GOOGLE,key='mock-only',status=lambda:{'models':[[g.MODEL],[],[]],'catalog':[]},call=lambda *a: (_ for _ in ()).throw(RuntimeError('provider test')))
        with patch.object(server,'router',r):
            for code in (502,502,429):
                self.assertEqual(self.client.post('/guest/api/next',json={}).status_code,code)
        self.assertEqual(self.client.get('/guest/api/status').json()['step'],0)
        self.assertEqual(self.client.get('/api/guest/config',auth=self.auth).json()['remaining']['script'],0)

if __name__=='__main__':unittest.main()
