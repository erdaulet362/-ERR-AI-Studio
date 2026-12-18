import os,tempfile,unittest
from fastapi.testclient import TestClient
from server import app
class FoundationTest(unittest.TestCase):
 def test_lifecycle(self):
  with tempfile.TemporaryDirectory() as d:
   os.environ['STUDIO_DB']=d+'/test.db'
   c=TestClient(app,headers={'x-studio':'1'})
   p=c.post('/api/studio/projects',json={'title':'Test'});self.assertEqual(p.status_code,200);i=p.json()['id']
   self.assertEqual(c.get('/api/studio/projects').json()[0]['id'],i)
   self.assertEqual(c.put('/api/studio/projects/'+i,json={'title':'New'}).status_code,200)
   j=c.post('/api/studio/projects/'+i+'/tasks',json={'stage':'render'}).json()['id']
   self.assertEqual(c.post('/api/studio/tasks/'+j+'/cancel').json()['state'],'cancelled')
   self.assertEqual(c.get('/api/studio/projects/'+i+'/tasks').json()[0]['state'],'cancelled')
   self.assertEqual(c.post('/api/studio/projects/'+i+'/tasks',json={'stage':'bad'}).status_code,422)
if __name__=='__main__':unittest.main()
