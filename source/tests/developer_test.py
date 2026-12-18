import os,unittest,tempfile,sqlite3
from pathlib import Path
from unittest.mock import patch
import developer_agent as dev
from fastapi import HTTPException
class AgentTests(unittest.TestCase):
 def test_block(self):
  with patch.dict(os.environ,{'RENDER':'true','STUDIO_DEVELOPER':'1'}):
   with self.assertRaises(HTTPException):dev.history()
  with self.assertRaises(HTTPException):dev.snapshot('../server')
  with patch.dict(dev.pins,{'clipper':{'clipper.py':'changed'}}):
   with self.assertRaises(HTTPException):dev.snapshot('clipper')
 @unittest.skipUnless(Path('/usr/bin/bwrap').exists(),'Bubblewrap missing')
 def test_sandbox(self):
  with tempfile.TemporaryDirectory() as d,patch.object(dev,'store',Path(d)),patch.dict(os.environ,{'STUDIO_DEVELOPER':'1','RENDER':''}):
   for name in dev.pins:
    self.assertTrue(dev.run(dev.Review(module=name))['passed'])
   with sqlite3.connect(d+'/backup.db') as c:
    self.assertEqual(c.execute('pragma integrity_check').fetchone()[0],'ok')
    self.assertEqual(c.execute('select count(*) from events').fetchone()[0],4)
 def test_cloud_static_only(self):
  with tempfile.TemporaryDirectory() as d,patch.object(dev,'store',Path(d)),patch.dict(os.environ,{'STUDIO_PASSWORD':'test','RENDER':'true'},clear=True),patch('developer_agent.isolated',side_effect=AssertionError):
   self.assertIsNone(dev.run(dev.Review(module='timing'))['passed'])
   self.assertEqual(dev.history()['events'][0]['state'],'static')
