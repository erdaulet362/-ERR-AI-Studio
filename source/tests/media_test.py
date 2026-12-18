import io, unittest
from PIL import Image
from fastapi.testclient import TestClient
from server import app
class MediaTest(unittest.TestCase):
 def test_chroma(self):
  im=Image.new('RGB',(2,1));im.putdata([(0,177,64),(30,20,10)]);b=io.BytesIO();im.save(b,format='PNG');c=TestClient(app,headers={'x-studio':'1'});r=c.post('/api/media/chroma',files={'file':('a.png',b.getvalue(),'image/png')});self.assertEqual(r.status_code,200);self.assertEqual(list(Image.open(io.BytesIO(r.content)).getdata())[0][3],0);self.assertEqual(list(Image.open(io.BytesIO(r.content)).getdata())[1][3],255)
 def test_resize(self):
  b=io.BytesIO();Image.new('RGB',(20,10)).save(b,format='PNG');c=TestClient(app,headers={'x-studio':'1'});r=c.post('/api/media/resize?width=40',files={'file':('a.png',b.getvalue(),'image/png')});self.assertEqual(Image.open(io.BytesIO(r.content)).size,(40,20));self.assertEqual(c.post('/api/media/resize?width=99999',files={'file':('a.png',b.getvalue(),'image/png')}).status_code,422)
