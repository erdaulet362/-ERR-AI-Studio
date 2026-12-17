import os,tempfile,unittest
from unittest.mock import patch,Mock
from fastapi.testclient import TestClient
from server import app
from studio_ops import tick
class OpsTest(unittest.TestCase):
 def test_records_jobs_backup(self):
  with tempfile.TemporaryDirectory() as d,patch.dict(os.environ,{'STUDIO_DB':d+'/db','FREELLMAPI_URL':'https://example.test/v1','FREELLMAPI_KEY':'test','FREE_MODELS':'free-test'}):
   c=TestClient(app,headers={'x-studio':'1'});p=c.post('/api/studio/projects',json={'title':'Test'}).json()['id'];base='/api/ops/projects/'+p
   self.assertEqual(c.post(base+'/records',json={'kind':'world','payload':{'story':'original'}}).status_code,200)
   self.assertEqual(c.get(base+'/backup').json()['records'][0]['payload']['story'],'original')
   j={'kind':'script','text':'test','model':'free-test'}
   self.assertEqual(c.post(base+'/jobs',json={**j,'model':'paid'}).status_code,503)
   i=c.post(base+'/jobs',json=j).json()['id'];self.assertEqual(c.post('/api/ops/jobs/'+i+'/cancel').status_code,200)
   c.post(base+'/jobs',json=j);r=Mock();r.json.return_value={'choices':[{'message':{'content':'Original script'}}]}
   with patch('studio_ops.Router.request',return_value=r):self.assertTrue(tick())
   self.assertEqual(c.get(base+'/jobs').json()[0]['state'],'completed')
