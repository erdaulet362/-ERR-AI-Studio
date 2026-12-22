import base64, io, json, os, subprocess, tempfile, unittest, wave
from pathlib import Path
from unittest.mock import patch
import httpx
from PIL import Image
from fastapi.testclient import TestClient
import server, free_media
from free_router import Router
from shared_core.studio_slot import studio_slot

SCENE='SCENE 1\nDURATION: 2\nVISUAL: A blue box\nCAMERA: Static\nNARRATION: Сәлем!\nSOUND: Quiet'
class PipelineTests(unittest.TestCase):
 def test_end_to_end(self):
  img=io.BytesIO(); Image.new('RGB',(432,768),'#3a7aaf').save(img,'PNG')
  wav=io.BytesIO()
  with wave.open(wav,'wb') as w:
   w.setparams((1,2,24000,0,'NONE',''));w.writeframes(b'\0\0'*24000)
  env={'FREELLMAPI_URL':free_media.GOOGLE,'FREELLMAPI_KEY':'test-only','FREE_MODELS':'gemini-3.5-flash-lite'}
  hosts=[]
  def transport(req):
   hosts.append(req.url.host)
   if req.url.host=='image.pollinations.ai':
    self.assertNotIn('authorization',req.headers)
    self.assertNotIn('x-goog-api-key',req.headers)
    return httpx.Response(200,content=img.getvalue(),headers={'content-type':'image/png'})
   if req.method=='GET':
    return httpx.Response(200,json={'data':[{'id':'gemini-3.5-flash-lite'},{'id':free_media.TTS_MODEL}]})
   if req.url.path.endswith('chat/completions'):return httpx.Response(200,json={'choices':[{'message':{'content':SCENE}}]})
   return httpx.Response(200,json={'steps':[{'type':'model_output','content':[{'type':'audio','data':base64.b64encode(wav.getvalue()).decode()}]}]})
  with tempfile.TemporaryDirectory() as d,httpx.Client(transport=httpx.MockTransport(transport)) as provider:
   router=Router(env,provider)
   with patch.dict(os.environ,{'STUDIO_DATA':d,'ERR_HEAVY_LOCK':str(Path(d)/'heavy.lock'),'RENDER':'','STUDIO_PASSWORD':''}),patch.object(server,'router',router),patch.object(server,'gateway',router.request),patch.object(free_media,'_image_next',0),patch.object(free_media,'image',side_effect=lambda text,ratio:real_image(text,ratio,provider)),patch.object(free_media,'speech',side_effect=lambda r,t,v:real_speech(r,t,v,provider)):
    c=TestClient(server.app,headers={'x-studio':'1'})
    cap=c.get('/api/status').json();self.assertTrue(cap['free_media']['tts']);self.assertTrue(cap['video'])
    self.assertEqual(c.post('/api/script',json={'text':'Example','model':'gemini-3.5-flash-lite','lang':'kk'}).json()['text'],SCENE)
    with studio_slot():
     self.assertEqual(c.post('/api/free-image',json={'text':'test'}).status_code,429)
    still=c.post('/api/free-image',json={'text':'blue box','ratio':'9:16'}); self.assertEqual(still.status_code,200)
    self.assertEqual(c.post('/api/free-speech',json={'text':'Сәлем!'}).status_code,403)
    audio=c.post('/api/free-speech',json={'text':'Сәлем!','free_tier':True});self.assertEqual(audio.status_code,200)
    cfg={'ratio':'9:16','resolution':'720p','quality':26,'fps':24,'mbps':3,'scenes':[{'sec':2,'zoom':True,'cues':[{'text':'Сәлем!','start':0,'end':1}]}]}
    r=c.post('/render',data={'config':json.dumps(cfg)},files=[('scene',('s.png',still.content,'image/png')),('audio',('a.wav',audio.content,'audio/wav'))])
    self.assertEqual(r.status_code,200,r.text[:80] if r.status_code!=200 else '')
    f=Path(d)/'test.mp4';f.write_bytes(r.content)
    streams=json.loads(subprocess.check_output(['ffprobe','-v','error','-show_streams','-of','json',f]))['streams']
    self.assertEqual((streams[0]['width'],streams[0]['height']),(720,1280))
    self.assertAlmostEqual(float(streams[0]['duration']),2,places=1)
    self.assertEqual(streams[1]['codec_name'],'aac')
    subprocess.run(['ffmpeg','-v','error','-xerror','-threads','1','-i',f,'-f','null','-'],check=True,timeout=30)
    self.assertFalse((Path(d)/'heavy.lock').exists())
    self.assertEqual(set(hosts),{'image.pollinations.ai','generativelanguage.googleapis.com'})
real_image=free_media.image
real_speech=free_media.speech
