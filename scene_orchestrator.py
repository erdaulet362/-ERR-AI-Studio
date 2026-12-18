"""One-command scene production using the existing Studio role and SQLite layer."""
import argparse
import asyncio
from collections import Counter
import fcntl
import inspect
import json
import os
from pathlib import Path
import subprocess
import sys
import wave

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from PIL import Image

from night_release import (
    Handoff, STUDIO, ROOT, PROJECT, EP, atomic_json, check, checksum, narrative, run,
)
from scene_skills import route
from scene_recovery import Recovery, ToolFailure, failure, files, revision, now

REVIEW = PROJECT / "review"
MEDIA = REVIEW / "NightWindow-Scene.mp4"


async def mcp_call(name, snapshot=None, project=None):
    params = StdioServerParameters(command=sys.executable, args=[str(STUDIO/"tools/review_mcp.py")])
    async with asyncio.timeout(35):
        async with stdio_client(params) as (reader, writer):
            async with ClientSession(reader, writer) as session:
                await session.initialize()
                available = {tool.name for tool in (await session.list_tools()).tools}
                check(name in available, "Missing local MCP tool: " + name)
                arguments = {"snapshot": str(snapshot)} if snapshot else {}
                if project:
                    arguments["project"] = project
                reply = await session.call_tool(name, arguments)
                check(not reply.isError, "Local MCP call failed: " + name + ": " + "\n".join(getattr(x, "text", "") for x in reply.content))
                result = reply.structuredContent or json.loads(reply.content[0].text)
                if "incident" in result:
                    raise ToolFailure(**result["incident"])
                return result


def pcm(path, channels):
    with wave.open(str(path)) as source:
        check(source.getnchannels()==channels and source.getframerate()==48000,
              "Unexpected PCM layout: " + path.name)
        return source.getnframes()


def inspect_critic(digest, path=REVIEW / "final_review.json"):
    if not path.is_file():
        return {"status": "awaiting_independent_review", "sha256": digest}
    record = json.loads(path.read_text())
    if record.get("sha256") != digest:
        return {"status": "stale_independent_review", "sha256": digest}
    check(record.get("verdict") in {"reviewable","needs_changes"} and
          isinstance(record.get("findings"),list) and record["findings"] and
          isinstance(record.get("limits"),list), "Incomplete critic report")
    return {"status": record["verdict"], "report": str(path.relative_to(PROJECT)),
            "report_sha256": checksum(path), "sha256": digest}


def execute(rebuild, state_dir, snapshot):
    roles = sorted(p.stem for p in (ROOT/".codex/agents").glob("*.toml"))
    routes = route(ROOT,STUDIO,roles)
    diagnostics = state_dir != REVIEW
    scope = "/scene-review/" if not diagnostics else "/scene-diagnostic/" + revision(str(state_dir))[:16] + "/"
    ops = Handoff(scope=scope)
    report_dir = state_dir if diagnostics else STUDIO
    recover = Recovery(state_dir/"checkpoint.json", report_dir/"UNRESOLVED_ERRORS.md", report_dir/"ERROR_MEMORY.md")
    stages = {}
    outcomes = {}
    hooks = []
    current_hook = None

    def step(role, kind, parents, action):
        check(role not in stages, "Duplicate stage " + role)
        stages[role] = (kind, parents, action)

    def hook(name, action):
        nonlocal current_hook
        current_hook = name
        try:
            result = action()
        except Exception:
            hooks.append({"hook":name,"status":"failed"})
            raise
        hooks.append({"hook":name,"status":"done"})
        current_hook = None
        return result

    step("trend_hunter","research",[],lambda: hook(
        "preflight.mcp_cached_research",lambda:asyncio.run(mcp_call("research_snapshot",snapshot))))

    def competitors(evidence):
        data=json.loads(snapshot.read_text())
        check(evidence["generated_at"]==data["generated_at"],"Research changed during handoff")
        candidates=data.get("public_index",{}).get("records",[])
        return {"index_links":[row["url"] for row in candidates if row.get("url")],
                "date_status":"index only","watch_analysis":"unavailable"}
    step("competitor_analyst","research",["trend_hunter"],competitors)
    step("audience_analyst","analytics",["trend_hunter","competitor_analyst"],
         lambda inputs,candidates: {"platform_status":{k: inputs["sources"][k]["status"] for k in ("YouTube","TikTok","Instagram")},
                                    "sample_mode":"cached, channel metrics unavailable",
                                    "candidate_count":len(candidates["index_links"])})
    step("market_researcher","providers",[],
         lambda: {"voice_model":"Kokoro-82M int8","available":(ROOT/".voice/kokoro-v1.0.int8.onnx").is_file(),
                    "reference_voice":"Piper LJSpeech, public-domain dataset","usage":"local CPU"})
    step("showrunner","calendar",["market_researcher"],
         lambda model: {"seconds":43,"language":"en","approval_scope":"scene review only","voice":model["voice_model"]})
    step("story_psychologist","world",["showrunner"],
         lambda brief: {"speaker_counts":dict(Counter(r[1] for r in narrative() if r[0]<brief["seconds"])),
                        "hook":next(r for r in narrative() if r[1]=="June")[:2]})
    step("story_writer","scenes",["showrunner","story_psychologist"],
         lambda brief, _: {"dialogue":[r for r in narrative() if r[0]<brief["seconds"]],
                           "source_sha256":checksum(EP/"s01e01.dialogue")})
    step("economy_auditor","budgets",["market_researcher","showrunner"],
         lambda model, _: {"paid_calls_allowed":0,"budget_usd":0,"model_available":model["available"]})

    def continuity(story):
        timings=json.loads((EP/"timing.json").read_text())[:len(story["dialogue"])]
        check([r[:3] for r in story["dialogue"]]==[[r[0],r[2],r[3]] for r in timings],"Script and takes diverged")
        return {"takes":[{"start":r[0],"end":r[1],"name":r[2],"file":r[5]} for r in timings]}
    step("continuity_editor","characters",["story_writer"],continuity)
    step("retention_director","motion",["story_psychologist","story_writer"],
         lambda character,script: {"hook_seconds":character["hook"][0],"dialogue_beats":len(script["dialogue"]),
                                   "metric":"editorial timing"})
    step("cinematography_director","scenes",["retention_director"],
         lambda value: {"hook_seconds":value["hook_seconds"],"opening_source_sha256":checksum(PROJECT/"visual.py"),
                        "shot_source_sha256":checksum(EP/"rendered/0.mp4")})
    step("art_director","assets",["cinematography_director"],
         lambda _: {"assets":{p.name:{"size":list(Image.open(p).size),"sha256":checksum(p)}
                              for p in sorted((PROJECT/"assets").glob("*.png"))}})
    step("copyright_inspector","reviews",["art_director","market_researcher"],
         lambda art,model: {"asset_count":len(art["assets"]),"credits_sha256":checksum(PROJECT/"CREDITS.txt"),
                            "voice_model":model["voice_model"],"scope":"local provenance"})
    step("animation_director","motion",["art_director","cinematography_director"],
         lambda art,camera: {"inputs":list(art["assets"]),"renderer":"Skia","picture_input":camera["shot_source_sha256"]})
    step("voice_director","voices",["continuity_editor","showrunner"],
         lambda canon,brief: {"model":brief["voice"],"takes":[
             {"file":r["file"],"frames":pcm(EP/"voice"/r["file"],1)}
             for r in canon["takes"]]})
    step("music_composer","assets",["retention_director"],
         lambda rhythm: {"score_source_sha256":checksum(REVIEW/"mix_review.py"),
                         "hook_seconds":rhythm["hook_seconds"],"stem":"music.wav"})
    step("sound_designer","assets",["voice_director","music_composer"],
         lambda voice,music: {"take_count":len(voice["takes"]),"music_track":music["stem"],
                             "events":json.loads((REVIEW/"events.json").read_text())})

    def render(animation,sound,budget):
        check(budget["model_available"] and budget["paid_calls_allowed"]==0,"Invalid budget / voice input")
        output=hook("render.build_sh",lambda:run(
            ["bash","review/build.sh"],env={**os.environ,"ERR_SCENE_FORCE":str(int(rebuild))},
            capture_output=True,text=True).stdout.strip())
        check(len(sound["events"])>0 and animation["renderer"]=="Skia","Missing render input")
        return {"output":str(MEDIA.relative_to(PROJECT)),"sha256":checksum(MEDIA),"build":output}
    step("editor_renderer","editor",["animation_director","sound_designer","economy_auditor"],render)

    def quality(edit):
        media=hook("post_render.mcp_probe",lambda:asyncio.run(mcp_call("probe_scene")))
        check(media["sha256"]==edit["sha256"] and media["duration"]==43,"MP4 changed or has wrong duration")
        video,audio,subs=media["streams"]
        check([video["width"],video["height"],video["avg_frame_rate"],video["nb_frames"]]==[1920,1080,"30/1","1290"]
              and audio["sample_rate"]=="48000" and subs["codec_name"]=="mov_text","Media gate failed")
        captions=run(["ffmpeg","-v","error","-i",str(MEDIA),"-map","0:s:0","-f","srt","-"],
                     capture_output=True,text=True).stdout
        check(captions.split()==(REVIEW/"NightWindow-Scene.srt").read_text().split(),"Caption gate failed")
        for stem in ("voice","music","sfx","ambience"):
            check(pcm(REVIEW/(stem+".wav"),2)==43*48000,"Stem gate failed")
        media["decode_log_sha256"]=checksum(REVIEW/"decode.log")
        return media
    step("quality_reviewer","quality",["editor_renderer"],quality)
    step("final_critic","reviews",["quality_reviewer","copyright_inspector"],
         lambda media,_:hook("post_render.independent_review_gate",lambda:inspect_critic(media["sha256"])))

    def cover():
        path=EP/"NightWindow-Cover.jpg"
        with Image.open(path) as image:
            check(image.size==(1280,720),"Invalid cover")
        result=hook("package.playwright_cover",lambda:run(
            [sys.executable,STUDIO/"tools/browser_check.py",path],
            timeout=15,capture_output=True,text=True).stdout.strip())
        return {"sha256":checksum(path),"browser_validation":result}
    step("thumbnail_designer","assets",[],cover)

    def package(critic,cover):
        meta=json.loads((EP/"youtube.json").read_text())
        title=meta["title"].strip()
        check(0<len(title)<=100 and len(meta["description"])<=5000,"Invalid packaging metadata")
        return {"title":title,"cover_sha256":cover["sha256"],
                "state":"awaiting_owner_approval" if critic["status"]=="reviewable" else "held_for_review",
                "published":False}
    step("youtube_packager","channels",["final_critic","thumbnail_designer"],package)
    check(set(stages)==set(roles),"Incomplete role chain")
    voices = [EP/"voice"/f"{i:02}.wav" for i in range(8)]
    stems = [REVIEW/(stem+".wav") for stem in ("voice","music","sfx","ambience")]
    render_outputs = [MEDIA,REVIEW/"NightWindow-Scene.srt",REVIEW/"decode.log",
                      REVIEW/"check.txt",REVIEW/"mix.wav",*stems]
    mcp_server = STUDIO/"tools/review_mcp.py"
    inputs = {
        "trend_hunter":[snapshot,mcp_server],
        "competitor_analyst":[snapshot],
        "market_researcher":[ROOT/".voice/kokoro-v1.0.int8.onnx"],
        "story_psychologist":[EP/"s01e01.dialogue"],
        "story_writer":[EP/"s01e01.dialogue"],
        "continuity_editor":[EP/"timing.json"],
        "cinematography_director":[PROJECT/"visual.py",EP/"rendered/0.mp4"],
        "art_director":list((PROJECT/"assets").glob("*.png")),
        "copyright_inspector":[PROJECT/"CREDITS.txt"],
        "voice_director":voices,
        "music_composer":[REVIEW/"mix_review.py"],
        "sound_designer":[REVIEW/"events.json"],
        "editor_renderer":[REVIEW/"build.sh", REVIEW/"mix_review.py", REVIEW/"events.json",
                           EP/"timing.json",EP/"s01e01.srt",*voices],
        "quality_reviewer":[mcp_server,*render_outputs],
        "final_critic":[REVIEW/"final_review.json",MEDIA],
        "thumbnail_designer":[EP/"NightWindow-Cover.jpg",STUDIO/"tools/browser_check.py"],
        "youtube_packager":[EP/"youtube.json"],
    }
    outputs = {"editor_renderer": render_outputs,
               "thumbnail_designer": [EP/"mobile-cover-check.png"]}
    helpers = {"trend_hunter":[mcp_call], "story_psychologist":[narrative],
               "story_writer":[narrative], "voice_director":[pcm],
               "quality_reviewer":[mcp_call,pcm], "final_critic":[inspect_critic]}
    for role,(kind,parents,action) in stages.items():
        check(all(parent in outcomes for parent in parents),"Stages out of order: "+role)
        unavailable = [parent for parent in parents if parent not in ops.done]
        if unavailable:
            outcomes[role]={"status":"blocked","dependencies":unavailable}
            continue
        current_hook=None
        used_skills = {name:data for name,data in routes[role].items() if data["selected"]}
        key=revision({"schema":1,"impl":inspect.getsource(action),
                      "helpers":[inspect.getsource(fn) for fn in helpers.get(role,[])],
                      "files":files([*inputs.get(role,[]), ROOT/".codex/agents"/(role+".toml")]),
                      "skills":used_skills,"upstream":[ops.done[parent]["digest"] for parent in parents]})
        out=outputs.get(role,[])
        mode,old=recover.plan(role,key,out,rebuild and role=="editor_renderer")
        if mode=="circuit_open":
            outcomes[role]={"status":mode,"attempts":old["attempts"]}
            continue
        hook_start=len(hooks)
        if mode=="cached":
            result=old["result"]
            hooks.extend({"hook":name,"status":"cached"} for name in old.get("hooks",[]))
        else:
            attempts=recover.start(role,key,old)
            try:
                result=action(*(ops.done[parent]["result"]["artifact"] for parent in parents))
            except Exception as exc:
                issue=failure(role,current_hook,exc,task=kind,
                              dependents=[name for name,(_,deps,_) in stages.items() if role in deps],
                              attempts=attempts)
                recover.save(role,{"status":"failed","key":key,"attempts":attempts,"issue":issue})
                outcomes[role]={"status":"failed","attempts":attempts,"code":issue["code"]}
                continue
        try:
            missing = [path for path,digest in files(out).items() if digest is None]
            check(not missing, "Missing required stage outputs: " + ", ".join(missing))
            ops.save(role,kind,parents,{"artifact":result,"selected_skills":list(used_skills),
                                       "execution":"local_role_handler"})
        except Exception as exc:
            attempts=old.get("attempts",1) if mode=="cached" else attempts
            issue=failure(role,"stage output / SQLite handoff",exc,task=kind,
                          dependents=[name for name,(_,deps,_) in stages.items() if role in deps],attempts=attempts)
            recover.save(role,{"status":"failed","key":key,"attempts":attempts,"issue":issue})
            outcomes[role]={"status":"failed","attempts":attempts,"code":issue["code"]}
            continue
        if mode=="run":
            recover.complete(role,key,result,out,old,[item["hook"] for item in hooks[hook_start:]])
        outcomes[role]={"status":"cached" if mode=="cached" else "done"}
    packaged=ops.done.get("youtube_packager",{}).get("result",{}).get("artifact",{})
    package_state=packaged.get("state","held_for_failed_dependencies")
    status=package_state if len(ops.done)==len(roles) else "partial"
    atomic_json(state_dir/"orchestrator.json",{"time":now(),"role_count":len(ops.done),
        "skills_routed":sum(map(len,routes.values())),"roles":ops.done,"outcomes":outcomes,
        "skill_routes":routes,"hooks":hooks,"status":status,"package_state":package_state,"project_id":ops.project})
    print(json.dumps({"roles": len(ops.done),"outcomes":dict(Counter(x["status"] for x in outcomes.values())),
                      "hooks":hooks,"status":status}))
    return 0 if len(ops.done)==len(roles) else 2


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--rebuild",action="store_true",help="Remix and validate the scene, reusing picture")
    parser.add_argument("--state-dir",type=Path,default=REVIEW,help="Isolated checkpoint and incident report")
    parser.add_argument("--research-snapshot",type=Path,default=STUDIO/"runtime/research/night-window-30.json")
    args=parser.parse_args()
    state_dir=args.state_dir.resolve()
    state_dir.mkdir(parents=True,exist_ok=True)
    with (REVIEW/"orchestrator.lock").open("a") as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        raise SystemExit(execute(args.rebuild,state_dir,args.research_snapshot.resolve()))
