import base64, io, unittest, wave
from types import SimpleNamespace
from unittest.mock import patch
import httpx
from PIL import Image
from fastapi import HTTPException
import free_media as fm

class MediaTests(unittest.TestCase):
 def test_speech(self):
  b=io.BytesIO()
  with wave.open(b,'wb') as w:
   w.setparams((1,2,24000,0,'NONE',''));w.writeframes(b'\0\0'*240)
  def handler(req):
   self.assertEqual(req.url.host,'generativelanguage.googleapis.com')
   self.assertEqual(req.headers['x-goog-api-key'],'mock-key')
   return httpx.Response(200,json={'steps':[{'type':'model_output','content':[{'type':'audio','data':base64.b64encode(b.getvalue()).decode()}]}]})
  r=SimpleNamespace(url=fm.GOOGLE,key='mock-key',status=lambda:{'catalog':[fm.TTS_MODEL]})
  with httpx.Client(transport=httpx.MockTransport(handler)) as c:
   self.assertEqual(fm.speech(r,'Сәлем','Kore',c),b.getvalue())
   r.url='https://example.org/v1'
   with self.assertRaises(HTTPException):fm.speech(r,'hello','Kore',c)
 def test_sana_and_cooldown(self):
  b=io.BytesIO();Image.new('RGB',(128,128)).save(b,'PNG')
  def handler(req):
   self.assertEqual(req.url.host,'image.pollinations.ai')
   self.assertNotIn('authorization',req.headers)
   self.assertNotIn('x-goog-api-key',req.headers)
   return httpx.Response(200,content=b.getvalue(),headers={'content-type':'image/png'})
  with patch.object(fm,'_image_next',0),httpx.Client(transport=httpx.MockTransport(handler)) as c:
   self.assertTrue(fm.image('hello world',client=c).startswith(b'\x89PNG'))
   with self.assertRaises(HTTPException) as e:fm.image('another',client=c)
   self.assertEqual(e.exception.status_code,429)
if __name__=='__main__':unittest.main()
