"""Run bounded studio reasoning with local handoffs and opt-in public experiments."""
from contextlib import contextmanager
import fcntl
import hashlib
import json
import os
from pathlib import Path
import subprocess
import time

from fastapi import HTTPException
from free_router import Router
from model_context import ContextHandoff, COVER_EXPERIMENT, PUBLIC_COVER, retry_at, validated_answer
from scene_recovery import atomic_write, revision

STUDIO=Path(__file__).resolve().parent
ROOT=STUDIO.parent
SAFE_ERRORS={"timeout","network","invalid_key","denied","route","quota","billing_blocked","temporary",
             "provider","url","key","catalog","allowlist","no_provider","no_match","model_blocked"}


class ProductionModels:
    def __init__(self, cache, *, router=None, quota_dir=None, experiments=None):
        self.cache=cache
        self.router=Router() if router is None else router
        self.quota_dir=quota_dir or STUDIO/"runtime/model-quota"
        self.experiments=os.getenv("FREELLMAPI_EXPERIMENTS","") if experiments is None else experiments
        self.weights=STUDIO/"tools/llama/qwen.gguf"
        self.remote_open=self.router.enabled

    @contextmanager
    def _remote_slot(self):
        self.quota_dir.mkdir(parents=True,exist_ok=True,mode=0o700)
        route=hashlib.sha256(self.router.url.encode()).hexdigest()
        with (self.quota_dir/(route+".lock")).open("a") as lock:
            fcntl.flock(lock,fcntl.LOCK_EX)
            yield self.quota_dir/(route+".json")

    def _remote_choice(self):
        """At most one cloud completion. A quota error pauses the whole route."""
        with self._remote_slot() as quota:
            if quota.is_file():
                try:
                    until=float(json.loads(quota.read_text())["until"])
                except (ValueError,TypeError,KeyError):
                    return None,"invalid_quota_checkpoint"
                if until>time.time():
                    return None,"quota_cooldown"
            try:
                status=self.router.status()
                if status["reason"]=="quota":
                    atomic_write(quota,json.dumps({"until":retry_at(status.get("retry_after"))}))
                    self.remote_open=False
                    return None,"quota"
                allowed=[name for name in status["models"][0] if
                         name.endswith(":free") and name in self.router.models]
                if not status["remote"] or not allowed:
                    self.remote_open=False
                    return None,status["reason"] or "no_explicit_approved_free_model"
                response=self.router.request("chat/completions",single_attempt=True,model=allowed[0],
                    messages=[{"role":"user","content":PUBLIC_COVER}],max_tokens=8,temperature=0)
                answer=validated_answer(response.json()["choices"][0]["message"]["content"],choice=True)
                return {"backend":"FreeLLMAPI","model":allowed[0],"text":answer},None
            except HTTPException as exc:
                reason=exc.detail if isinstance(exc.detail,str) and exc.detail in SAFE_ERRORS else "provider_error"
                if exc.status_code==429 or reason=="quota":
                    atomic_write(quota,json.dumps({"until":retry_at((exc.headers or {}).get("Retry-After"))}))
                self.remote_open=False
                return None,reason
            except (ValueError,KeyError,IndexError,TypeError):
                self.remote_open=False
                return None,"invalid_response"

    def execute(self, role, instruction, brief, *, choice=False, upstream=(), facts=(), experiment=None):
        skill=ROOT/".agents/skills"/("jms-"+role.replace("_","-"))/"SKILL.md"
        skill_text=skill.read_text()
        procedure=next((line.strip() for line in skill_text.splitlines() if line.startswith("2.")),instruction)
        handoff=ContextHandoff(role,instruction,brief,tuple(upstream),tuple(facts))
        eligible=(experiment==COVER_EXPERIMENT and role=="thumbnail_designer" and choice
                  and self.experiments==COVER_EXPERIMENT and self.router.enabled)
        # A public experiment has the same bounded prompt at both model hops.
        # Local-only work carries its structured project context.
        prompt=PUBLIC_COVER if eligible else handoff.prompt(procedure,choice=choice)
        try:
            local=self.weights.stat()
        except FileNotFoundError:
            local=None
        prompt_sha256=hashlib.sha256(prompt.encode()).hexdigest()
        identity={"format":"validated-v2","prompt":prompt_sha256,"upstream":handoff.upstream,
                  "role":role,"skill":revision(skill_text),"choice":choice,
                  "local":[local.st_size,local.st_mtime_ns] if local else None,
                  "remote":self.router.url if eligible else "", "models":self.router.models if eligible else []}
        path=self.cache/(revision(identity)+".json")
        result=None
        reason="local_only"
        cached=None
        if path.is_file():
            try:
                cached=json.loads(path.read_text())
                if cached.get("prompt_sha256")!=prompt_sha256 or (not eligible and cached["backend"]!="local CPU"):
                    cached=None
                elif cached:
                    validated_answer(cached["text"],choice=choice)
            except (ValueError,KeyError,TypeError,AttributeError):
                cached=None
        if cached and (not eligible or cached["backend"]=="FreeLLMAPI"):
            return {**cached,"cache_hit":True}
        if eligible and self.remote_open:
            result,reason=self._remote_choice()
        elif eligible:
            reason="remote_circuit_open"
        if result is None:
            if cached and cached["backend"]=="local CPU":
                return {**cached,"cache_hit":True,"remote_status":reason}
            if local is None:
                raise ValueError("Local Qwen unavailable, remote status: "+reason)
            args=[STUDIO/"tools/draft",prompt]+(["--ab"] if choice else [])
            response=subprocess.run(args,cwd=STUDIO,text=True,capture_output=True,check=True,timeout=40)
            answer=validated_answer(response.stdout.partition("[end of text]")[0],choice=choice)
            result={"backend":"local CPU","model":"Qwen2.5-0.5B-Instruct Q4_K_M","text":answer,
                    "remote_status":reason}
        result.update({"prompt_sha256":prompt_sha256,"upstream":[list(entry) for entry in handoff.upstream],"checked_facts":[list(entry) for entry in handoff.facts],
                       "skill":skill.parent.name,"skill_instruction":procedure,
                       "quality":"validated_choice" if choice else "advisory_only",
                       "experimental":eligible})
        atomic_write(path,json.dumps(result,ensure_ascii=False,indent=2)+"\n")
        return {**result,"cache_hit":False}
