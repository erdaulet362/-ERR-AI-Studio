import unittest, tempfile, os, base64
from unittest.mock import patch
from fastapi.testclient import TestClient
from server import app
class PlanningTest(unittest.TestCase):
 def test_auth(self):
  with patch.dict(os.environ,{'STUDIO_PASSWORD':'test-only'}):
   c=TestClient(app);self.assertEqual(c.get('/api/status').status_code,401);self.assertEqual(c.get('/api/status',auth=('studio','test-only')).status_code,200)
 def test_plan(self):
  with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,{'STUDIO_DB':d+'/db'}):
   c=TestClient(app,headers={'x-studio':'1'});p=c.post('/api/studio/projects',json={'title':'test'}).json()['id'];r=c.post('/api/planning/'+p+'/pipeline',json={'mode':'full'});self.assertEqual(r.status_code,200);self.assertFalse(r.json()['automatic_execution']);self.assertEqual(len(c.get('/api/studio/projects/'+p+'/tasks').json()),10);self.assertEqual(c.post('/api/planning/'+p+'/pipeline',json={}).status_code,409)
 def test_metrics(self):
  c=TestClient(app,headers={'x-studio':'1'});r=c.post('/api/planning/metrics/compare',json={'previous_views':[100,200,300],'current_views':1000});self.assertEqual(r.json()['ratio'],5);self.assertEqual(r.json()['classification'],'strong')
