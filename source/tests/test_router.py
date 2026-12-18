import unittest,httpx,json,sys,os
from unittest.mock import patch
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from free_router import Router
from fastapi import HTTPException
from security import authorized

class Checks(unittest.TestCase):
    def setUp(self):
        self.env=dict(FREELLMAPI_URL=' https://example.org/v1/ ', FREELLMAPI_KEY='Bearer test', FREE_MODELS='one, two, denied, paid, auto, fusion',FREE_CHAT_FALLBACKS='two,denied,other')
        self.calls=[]
        self.code=429
        def fake(req):
            self.assertEqual(req.headers['Authorization'],'Bearer test')
            if req.method=='GET':
                self.assertEqual(req.url.path,'/v1/models')
                self.assertEqual(req.url.params['available'],'true')
                return httpx.Response(200,json={'data':[{'id':x} for x in ['one','two','other','auto','fusion']]+[dict(id='denied',available=False),dict(id='paid',pricing={'input':'2'})]})
            self.calls.append(json.loads(req.content)['model'])
            return httpx.Response(self.code if self.calls[-1]=='one' else 200)
        self.client=httpx.Client(transport=httpx.MockTransport(fake))
    def test_filter(self):
        status=Router(self.env,self.client).status()
        self.assertEqual(status['models'],[['one','two'],[],[]])
        self.assertNotIn('test',str(status))
    def test_url(self):
        self.assertEqual(Router(dict(self.env,FREELLMAPI_URL='https://example.org/'),self.client).url,'https://example.org/v1')
        for url in ['http://public.example.org','https://user:pass@example.org/v1','https://example.org/v1/v1']:
            self.assertEqual(Router(dict(self.env,FREELLMAPI_URL=url),self.client).status()['reason'],'url')
    def test_fallback(self):
        r=Router(self.env,self.client)
        r.request('chat/completions',model='one')
        self.assertEqual(self.calls,['one','two'])
    def test_no_retry(self):
        for self.code in [401,402,403,400,404]:
            self.calls=[]
            with self.assertRaises(HTTPException):Router(self.env,self.client).request('chat/completions',model='one')
            self.assertEqual(self.calls,['one'])
    def test_blocks(self):
        for name in ['auto','fusion','other','denied','paid']:
            with self.assertRaises(HTTPException):Router(self.env,self.client).request('chat/completions',model=name)
        self.assertEqual(self.calls,[])
    def test_render(self):
        with patch.dict(os.environ,{'RENDER':'true'},clear=True):
            self.assertFalse(authorized(''))
    def test_missing(self):
        self.assertEqual(Router(dict(self.env,FREELLMAPI_KEY=''),self.client).status()['reason'],'key')
        self.assertEqual(Router(dict(self.env,FREE_MODELS=''),self.client).status()['reason'],'allowlist')
if __name__=='__main__': unittest.main()
