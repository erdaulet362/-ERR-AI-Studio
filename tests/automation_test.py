import os,tempfile,unittest
from unittest.mock import patch
from fastapi.testclient import TestClient
from server import app
from automation import dispatch
class AutomationTest(unittest.TestCase):
 def test_dispatch(self):
  with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,{'STUDIO_DB':d+'/db','FREELLMAPI_URL':'http://localhost:8000/v1','FREELLMAPI_KEY':'test','FREE_MODELS':'test'}):
   c=TestClient(app,headers={'x-studio':'1'});p=c.post('/api/studio/projects',json={'title':'Test'}).json()['id'];url='/api/automation/'+p+'/schedules';data={'job':{'kind':'script','text':'Original story','model':'test'},'due_epoch':100,'interval_seconds':3600};r=c.post(url,json=data);self.assertEqual(r.status_code,200);self.assertEqual(dispatch(99),0);self.assertEqual(dispatch(100),1);self.assertEqual(dispatch(100),0);self.assertEqual(dispatch(3700),1);self.assertEqual(c.post('/api/automation/schedules/'+r.json()['id']+'/cancel').status_code,200);self.assertEqual(dispatch(8000),0)
