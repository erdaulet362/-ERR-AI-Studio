"""Offline regression tests for the diagnostics hotfix; no provider calls."""
import json
import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import httpx
from fastapi import HTTPException

SRC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SRC))
sys.path.insert(0, str(SRC.parent))
from free_router import Router
from scene_recovery import Recovery, files
import studio_ops
import automation
import foundation

class DiagnosticsTests(unittest.TestCase):
    def test_missing_cached_output(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            media = p / "scene.mp4"
            recovery = Recovery(p / "state.json", p / "errors.md", p / "resolved.md")
            recovery.state["render"] = {"status": "done", "key": "a", "outputs": files([media])}
            self.assertEqual(recovery.plan("render", "a", [media])[0], "run")
            media.write_bytes(b"fixture")
            recovery.state["render"]["outputs"] = files([media])
            self.assertEqual(recovery.plan("render", "a", [media])[0], "cached")
            media.unlink()
            self.assertEqual(recovery.plan("render", "a", [media])[0], "run")

    def test_discovery_and_queue(self):
        cfg = {"FREELLMAPI_URL": "https://err-freellmapi.onrender.com/v1",
               "FREELLMAPI_KEY": "test-only"}
        rows = [{"id": "test/a:free", "owned_by": "openrouter", "available": True},
                {"id": "test/b:free", "owned_by": "openrouter", "available": True},
                {"id": "paid", "owned_by": "openrouter", "available": True, "paid": True}]
        models = []
        def fake(req):
            if req.method == "GET":
                return httpx.Response(200, json={"data": rows})
            model = json.loads(req.content)["model"]
            models.append(model)
            return httpx.Response(429 if model == "test/a:free" else 200,
                json={"choices": [{"message": {"content": "fixture"}}]})
        with tempfile.TemporaryDirectory() as d, httpx.Client(transport=httpx.MockTransport(fake)) as client:
            router = Router(cfg, client)
            self.assertTrue(router.enabled)
            self.assertTrue(router.accepts_chat("test/a:free"))
            self.assertFalse(router.accepts_chat("paid"))
            self.assertFalse(Router(dict(cfg, FREE_MODELS=""), client).enabled)
            with patch.dict(os.environ, {"STUDIO_DB": str(Path(d)/"db")}), \
                 patch.object(studio_ops, "Router", return_value=router), \
                 patch.object(automation, "Router", return_value=router):
                p = foundation.create(foundation.Project(title="Fixture"))["id"]
                j = studio_ops.Job(kind="script", text="Fixture", model="test/a:free", language="en")
                job = studio_ops.enqueue(p, j)
                self.assertEqual(job["state"], "queued")
                self.assertTrue(studio_ops.tick())
                self.assertEqual(models, ["test/a:free", "test/b:free"])
                self.assertEqual(studio_ops.jobs(p)[0]["state"], "completed")
                schedule = automation.Schedule(job=j, due_epoch=1, interval_seconds=0)
                automation.create(p, schedule)
                self.assertEqual(automation.dispatch(1), 1)
                with self.assertRaises(HTTPException):
                    studio_ops.enqueue(p, studio_ops.Job(kind="script", text="Fixture", model="paid"))

    def test_queue_reason_not_generic_or_secret(self):
        cfg={"FREELLMAPI_URL":"http://localhost:8000/v1", "FREELLMAPI_KEY":"test-only", "FREE_MODELS":"a"}
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ, {"STUDIO_DB": str(Path(d)/"db")}):
            router=Router(cfg)
            with patch.object(studio_ops,"Router",return_value=router):
                p=foundation.create(foundation.Project(title="Fixture"))["id"]
                studio_ops.enqueue(p,studio_ops.Job(kind="script",text="Fixture",model="a"))
                with patch.object(router,"request",side_effect=HTTPException(502,"invalid_key")):
                    self.assertTrue(studio_ops.tick())
                row=studio_ops.jobs(p)[0]
                self.assertEqual(row["state"],"failed")
                self.assertIn("invalid_key",row["result"])
                self.assertNotIn("test-only",row["result"])

if __name__ == "__main__":
    unittest.main()
