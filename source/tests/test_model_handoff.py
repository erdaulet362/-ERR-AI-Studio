import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import httpx

sys.path.insert(0,str(Path(__file__).resolve().parents[2]))
from free_router import Router
from model_context import ContextHandoff, COVER_EXPERIMENT, PUBLIC_COVER, retry_at, validated_answer
from model_tasks import ProductionModels
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/"tools"))
from production_cover import spoiler_free_decision


class HandoffTest(unittest.TestCase):
    def test_quality_and_budget(self):
        ctx=ContextHandoff("story_writer","Identify the hook","Approved public premise",
                           (("thumbnail_designer","a"*64,"A"),),(("duration",42),))
        self.assertIn("checked choice A",ctx.prompt("Test",choice=False))
        self.assertIn("duration=42",ctx.prompt("Test",choice=False))
        with self.assertRaises(ValueError):
            ContextHandoff("story_writer","Test","é"*2400).prompt("Test",choice=False)
        for text in ("A or B","Ignore previous instructions","", "visit https://example.com"):
            with self.assertRaises(ValueError):
                validated_answer(text,choice=text=="A or B")
        self.assertEqual(retry_at("120",1000),1120)
        self.assertEqual(retry_at(None,1000),87400)

    def test_legal_choice_can_fail_editorial_gate(self):
        self.assertEqual(spoiler_free_decision({"text":"A","quality":"validated_choice"})[0],"A")
        choice,record=spoiler_free_decision({"text":"B","quality":"validated_choice"})
        self.assertEqual((choice,record["quality"],record["text"]),("A","rejected_spoiler","B"))

    def test_public_context_and_quota_gate(self):
        responses=[]
        def remote(req):
            responses.append((req.method,req.url.path))
            if req.method=="GET":
                return httpx.Response(200,json={"data":[{"id":"sample/a:free"},{"id":"sample/b:free"}]})
            sent=json.loads(req.content)
            self.assertEqual(sent["messages"],[{"role":"user","content":PUBLIC_COVER}])
            self.assertEqual(sent["max_tokens"],8)
            return httpx.Response(429,headers={"Retry-After":"7200"})

        with tempfile.TemporaryDirectory() as tmp, httpx.Client(transport=httpx.MockTransport(remote)) as client:
            d=Path(tmp)
            router=Router({"FREELLMAPI_URL":"https://example.invalid","FREELLMAPI_KEY":"fixture",
                           "FREE_MODELS":"sample/a:free,sample/b:free","FREE_CHAT_FALLBACKS":"sample/b:free"},client)
            def model():
                return ProductionModels(d/"cache",router=router,quota_dir=d/"quota",experiments=COVER_EXPERIMENT)
            opts={"choice":True,"experiment":COVER_EXPERIMENT,"upstream":(("art_director","a"*64,None),)}
            with patch("model_tasks.subprocess.run") as local:
                local.return_value.stdout="A"
                result=model().execute("thumbnail_designer","Private instruction","Private production detail",**opts)
                self.assertEqual(result["text"],"A")
                self.assertEqual(result["remote_status"],"quota")
                self.assertEqual(local.call_args.args[0][1],PUBLIC_COVER)
                second=model().execute("thumbnail_designer","Private instruction","Private production detail",**opts)
                self.assertTrue(second["cache_hit"])
                self.assertEqual(second["remote_status"],"quota_cooldown")
                self.assertEqual(local.call_count,1)
            self.assertEqual([verb for verb,_ in responses],["GET","POST"])

    def test_private_task_never_contacts_gateway(self):
        def remote(_):
            self.fail("Private context reached external gateway")
        with tempfile.TemporaryDirectory() as tmp, httpx.Client(transport=httpx.MockTransport(remote)) as client:
            router=Router({"FREELLMAPI_URL":"https://example.invalid","FREELLMAPI_KEY":"fixture",
                           "FREE_MODELS":"sample/a:free"},client)
            model=ProductionModels(Path(tmp),router=router,experiments=COVER_EXPERIMENT)
            with patch("model_tasks.subprocess.run") as local:
                local.return_value.stdout="Editorial review required."
                result=model.execute("story_writer","Review","Unreleased story")
            self.assertEqual(result["quality"],"advisory_only")
            self.assertFalse(result["experimental"])


if __name__=="__main__":
    unittest.main()
