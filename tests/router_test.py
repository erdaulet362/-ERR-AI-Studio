import os,sys,unittest
from unittest.mock import patch
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import httpx
from fastapi import HTTPException
from free_router import Router
class TestRouter(unittest.TestCase):
 def setUp(self):
  p=patch.dict(os.environ,{'FREELLMAPI_URL':'https://example.invalid/v1','FREELLMAPI_KEY':'test-only','FREE_MODELS':'a,b,auto','FREE_CHAT_FALLBACKS':'b,unknown'},clear=True);p.start();self.addCleanup(p.stop)
  catalog=patch('free_router.httpx.get',return_value=httpx.Response(200,json={'data':[{'id':'a'},{'id':'b'}]}));catalog.start();self.addCleanup(catalog.stop)
 def test_fallback(self):
  with patch('free_router.httpx.post',side_effect=[httpx.Response(429),httpx.Response(200)]) as m:
   Router().request('chat/completions',model='a');self.assertEqual([c.kwargs['json']['model'] for c in m.call_args_list],['a','b'])
 def test_unapproved(self):
  with patch('free_router.httpx.post') as m:
   with self.assertRaises(HTTPException):Router().request('chat/completions',model='auto')
   m.assert_not_called()
 def test_no_media_fallback(self):
  with patch.dict(os.environ,{'FREE_SPEECH_MODELS':'a'}),patch('free_router.httpx.post',return_value=httpx.Response(429)) as m:
   with self.assertRaises(HTTPException):Router().request('audio/speech',model='a')
   self.assertEqual(m.call_count,1)
 def test_auth_error(self):
  with patch('free_router.httpx.post',return_value=httpx.Response(401)) as m:
   with self.assertRaises(HTTPException):Router().request('chat/completions',model='a')
   self.assertEqual(m.call_count,1)
 def test_no_secret(self):self.assertNotIn('test-only',str(Router().status()))
 def test_disabled(self):
  with patch.dict(os.environ,{'FREELLMAPI_KEY':''}):self.assertFalse(Router().enabled)
if __name__=='__main__':unittest.main()

class Discovery(unittest.TestCase):
 def test_free(self):
  env={'FREELLMAPI_URL':'https://err-freellmapi.onrender.com/v1','FREELLMAPI_KEY':'test'}
  rows=[dict(id='x/a:free',available=True,owned_by='openrouter'),dict(id='x/b:free',available=True,owned_by='custom'),dict(id='x/c',available=True,owned_by='openrouter'),dict(id='x/d:free',available=True,owned_by='openrouter',paid=True)]
  with patch('free_router.httpx.get',return_value=httpx.Response(200,json={'data':rows})):
   self.assertEqual(Router(env).status()['models'][0],['x/a:free'])
   self.assertEqual(Router(dict(env,FREE_MODELS='')).status()['models'][0],[])
