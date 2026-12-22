import sys,unittest,httpx,json,os
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from free_router import Router,normalize
from fastapi.testclient import TestClient
from server import app

class GeminiTest(unittest.TestCase):
 def test_endpoint_and_provider(self):
  url='https://generativelanguage.googleapis.com/v1beta/openai'
  self.assertEqual(normalize(url),url)
  self.assertEqual(Router({'FREELLMAPI_URL':url,'FREELLMAPI_KEY':'x','FREE_MODELS':'gemini-3.5-flash-lite'}).provider,'gemini')
 def test_catalog(self):
  env={'FREELLMAPI_URL':'https://generativelanguage.googleapis.com/v1beta/openai','FREELLMAPI_KEY':'test-only','FREE_MODELS':'gemini-3.5-flash-lite'}
  def fake(req):
   self.assertEqual(req.headers['Authorization'],'Bearer test-only')
   if req.method=='GET':
    self.assertEqual(str(req.url),env['FREELLMAPI_URL']+'/models')
    return httpx.Response(200,json={'data':[{'id':'models/gemini-3.5-flash-lite'}]})
   self.assertEqual(req.url.path,'/v1beta/openai/chat/completions')
   self.assertEqual(json.loads(req.content)['model'],'gemini-3.5-flash-lite')
   return httpx.Response(200,json={'choices':[{'message':{'content':'ERR_OK'}}]})
  with httpx.Client(transport=httpx.MockTransport(fake)) as client:
   router=Router(env,client)
   self.assertEqual(router.status()['models'][0],['gemini-3.5-flash-lite'])
   response=router.request('chat/completions',model='gemini-3.5-flash-lite',messages=[{'role':'user','content':'test'}])
   self.assertEqual(response.json()['choices'][0]['message']['content'],'ERR_OK')
 def test_health_without_auth(self):
  with patch.dict(os.environ,{'RENDER':'true','STUDIO_PASSWORD':'test-only'}):
   client=TestClient(app)
   self.assertEqual(client.get('/healthz').status_code,200)
   self.assertEqual(client.get('/healthz').json(),{'status':'ok','version':'14.0'})
   self.assertEqual(client.get('/').status_code,401)
   self.assertEqual(client.get('/api/status').status_code,401)

if __name__=='__main__':unittest.main()

