import os,tempfile,unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from server import app
class MasterTest(unittest.TestCase):
 def test_subtitles(self):
  c=TestClient(app,headers={'x-studio':'1'});cue={'start_ms':0,'end_ms':1200,'text':'Сәлем'}
  r=c.post('/api/master/subtitles',json={'cues':[cue]});self.assertEqual(r.status_code,200);self.assertIn('00:00:01,200',r.json()['srt']);self.assertEqual(c.post('/api/master/subtitles',json={'cues':[cue,cue]}).status_code,422)
 def test_review_calendar(self):
  with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,{'STUDIO_DB':d+'/db'}):
   c=TestClient(app,headers={'x-studio':'1'});p=c.post('/api/studio/projects',json={'title':'Test'}).json()['id'];base='/api/master/'+p
   self.assertFalse(c.post(base+'/review',json={}).json()['ready_for_manual_review']);self.assertEqual(c.post(base+'/schedule',json={'title':'Test','due_epoch':1}).status_code,200);self.assertEqual(len(c.get(base+'/due').json()['due']),1)
