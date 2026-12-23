import json, os, tempfile, unittest
from pathlib import Path
from unittest.mock import patch
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
import office_connector as oc

TOKEN='x'*32
JOB={'project':'Auto Empire','type':'video','language':'kk','ratio':'9:16','resolution':'720p',
     'script':'Үш көріністі қысқа сценарий.','voice':'Kore',
     'scenes':[{'visual':'Алматы көшесі','narration':'Жоба басталды.','sec':5}],
     'publish':False}

class ConnectorTests(unittest.TestCase):
    def test_http_dependency_rejects_missing_and_bad_token(self):
        app=FastAPI();app.include_router(oc.api);client=TestClient(app)
        with tempfile.TemporaryDirectory() as d,patch.multiple(oc,DB=Path(d)/'jobs.sqlite3',RESULTS=Path(d)/'results'),patch.dict(os.environ,{'ERR_OFFICE_CONNECTOR_TOKEN':TOKEN},clear=True):
            self.assertEqual(client.get('/api/office/status').status_code,403)
            self.assertEqual(client.get('/api/office/status',headers={'X-ERR-Office-Token':'bad'}).status_code,403)
            self.assertEqual(client.get('/api/office/status',headers={'X-ERR-Office-Token':TOKEN}).status_code,200)
            made=client.post('/api/office/jobs',headers={'X-ERR-Office-Token':TOKEN},json=JOB)
            self.assertEqual(made.status_code,202)

    def test_disabled_and_token(self):
        with patch.dict(os.environ,{},clear=True):
            with self.assertRaises(HTTPException) as e: oc.require_token('')
            self.assertEqual(e.exception.status_code,503)
        with patch.dict(os.environ,{'ERR_OFFICE_CONNECTOR_TOKEN':TOKEN},clear=True):
            with self.assertRaises(HTTPException) as e: oc.require_token('bad')
            self.assertEqual(e.exception.status_code,403)
            self.assertIsNone(oc.require_token(TOKEN))

    def test_intake_status_cancel(self):
        with tempfile.TemporaryDirectory() as d,patch.multiple(oc,DB=Path(d)/'jobs.sqlite3',RESULTS=Path(d)/'results'),patch.dict(os.environ,{'ERR_OFFICE_CONNECTOR_TOKEN':TOKEN},clear=True):
            made=oc.create_job(oc.VideoJob.model_validate(JOB),None)
            self.assertEqual(made['status'],'accepted')
            self.assertEqual(made['mode'],'intake_only')
            status=oc.get_job(made['id'],None)
            self.assertEqual(status['project'],'Auto Empire')
            self.assertNotIn('payload',status)
            self.assertEqual(oc.cancel_job(made['id'],None)['status'],'cancelled')

    def test_worker_and_private_result(self):
        with tempfile.TemporaryDirectory() as d,patch.multiple(oc,DB=Path(d)/'jobs.sqlite3',RESULTS=Path(d)/'results'),patch.dict(os.environ,{'ERR_OFFICE_CONNECTOR_TOKEN':TOKEN,'ERR_OFFICE_CONNECTOR_WORKER':'1'},clear=True):
            made=oc.create_job(oc.VideoJob.model_validate(JOB),None)
            def processor(payload,folder,progress):
                progress('image',0,1);folder.mkdir(parents=True)
                (folder/'video.mp4').write_bytes(b'video')
                (folder/'subtitles.srt').write_text('subtitle')
                (folder/'subtitles.vtt').write_text('WEBVTT')
                manifest={'status':'done','files':['video.mp4']}
                (folder/'manifest.json').write_text(json.dumps(manifest))
                return manifest
            self.assertTrue(oc.process_one(processor))
            self.assertEqual(oc.get_job(made['id'],None)['status'],'done')
            response=oc.result_file(made['id'],'video.mp4',None)
            self.assertEqual(Path(response.path).read_bytes(),b'video')
            with self.assertRaises(HTTPException): oc.cancel_job(made['id'],None)

    def test_failure_is_generic(self):
        with tempfile.TemporaryDirectory() as d,patch.multiple(oc,DB=Path(d)/'jobs.sqlite3',RESULTS=Path(d)/'results'),patch.dict(os.environ,{'ERR_OFFICE_CONNECTOR_TOKEN':TOKEN},clear=True):
            made=oc.create_job(oc.VideoJob.model_validate(JOB),None)
            def fail(*args): raise RuntimeError('secret provider detail')
            oc.process_one(fail)
            status=oc.get_job(made['id'],None)
            self.assertEqual(status['status'],'failed')
            self.assertNotIn('secret',status['message'])

    def test_validation(self):
        with self.assertRaises(ValueError): oc.VideoJob.model_validate({**JOB,'publish':True})
        with self.assertRaises(ValueError): oc.VideoJob.model_validate({**JOB,'scenes':[{'visual':'x','narration':'x','sec':120}]*3})

if __name__=='__main__': unittest.main()
