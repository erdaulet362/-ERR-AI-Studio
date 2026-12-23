import os, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from fastapi import HTTPException
import office_connector as oc

TOKEN='x'*32
JOB={'project':'Auto Empire','type':'video','language':'kk','ratio':'9:16','resolution':'720p',
     'script':'Үш көріністі қысқа сценарий.',
     'scenes':[{'visual':'Алматы көшесі','narration':'Жоба басталды.','sec':5}],
     'publish':False}

class ConnectorTests(unittest.TestCase):
    def test_disabled_and_token(self):
        with patch.dict(os.environ,{},clear=True):
            with self.assertRaises(HTTPException) as e: oc.require_token('')
            self.assertEqual(e.exception.status_code,503)
        with patch.dict(os.environ,{'ERR_OFFICE_CONNECTOR_TOKEN':TOKEN},clear=True):
            with self.assertRaises(HTTPException) as e: oc.require_token('bad')
            self.assertEqual(e.exception.status_code,403)
            self.assertIsNone(oc.require_token(TOKEN))

    def test_intake_status_cancel(self):
        with tempfile.TemporaryDirectory() as d,patch.object(oc,'DB',Path(d)/'jobs.sqlite3'),patch.dict(os.environ,{'ERR_OFFICE_CONNECTOR_TOKEN':TOKEN}):
            job=oc.VideoJob.model_validate(JOB)
            made=oc.create_job(job,None)
            self.assertEqual(made['status'],'accepted')
            self.assertEqual(made['mode'],'intake_only')
            status=oc.get_job(made['id'],None)
            self.assertEqual(status['project'],'Auto Empire')
            self.assertNotIn('payload',status)
            self.assertEqual(oc.cancel_job(made['id'],None)['status'],'cancelled')

    def test_validation(self):
        bad={**JOB,'publish':True}
        with self.assertRaises(ValueError): oc.VideoJob.model_validate(bad)
        long={**JOB,'scenes':[{'visual':'x','narration':'x','sec':120}]*3}
        with self.assertRaises(ValueError): oc.VideoJob.model_validate(long)

if __name__=='__main__': unittest.main()
