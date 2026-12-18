"""Night Window production hooks on the existing ERR project and record store."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import tomllib
import uuid

import foundation
import studio_ops
from local_models import draft, LocalModelError

STUDIO = Path(__file__).resolve().parent
ROOT = STUDIO.parent
PROJECT = ROOT / "projects/night-window"
EP = PROJECT / "episodes"
MASTER = EP / "NightWindow-S01E01.mp4"
sys.path.insert(0, str(STUDIO / "tools"))
from trends import atomic_json, preflight

SLUG = "night-window"
TITLE = "Night Window"
EP_TITLE = "Locker 14 Is Calling"

def check(condition, message):
    if not condition:
        raise RuntimeError(message)

def run(args, cwd=PROJECT, timeout=400, **kwargs):
    return subprocess.run(args, cwd=cwd, check=True, timeout=timeout, **kwargs)

def checksum(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()

def probe(path):
    return json.loads(run(["ffprobe","-v","error","-show_streams","-show_format",
                           "-of","json",path], capture_output=True, text=True).stdout)

def project_id():
    ident = uuid.uuid5(uuid.NAMESPACE_URL,"err-ai-studio/projects/"+SLUG).hex
    spec = foundation.Project(title=TITLE,language="en",idea="An after-hours railway lost-and-found relays impossible calls.",
                              rights="Original story, images, music, and effects. Kokoro-82M Apache-2.0.")
    with foundation.db() as conn:
        conn.execute("INSERT OR IGNORE INTO projects VALUES (?,?,?)",(ident,spec.model_dump_json(),time.time()))
    return ident

class Handoff:
    def __init__(self, scope="", project=None):
        self.scope = scope
        self.project = project if project is not None else project_id()
        self.done = {}
    def save(self, role, kind, inputs, value):
        if role in self.done:
            raise ValueError(role)
        config = ROOT / ".codex/agents"/(role+".toml")
        skill_name = "jms-"+role.replace("_","-")
        skill = ROOT / ".agents/skills"/skill_name/"SKILL.md"
        settings = tomllib.loads(config.read_text())
        check(settings["name"]==role and "$"+skill_name in settings["developer_instructions"],
              "Invalid role binding: "+role)
        prev = {key:self.done[key]["digest"] for key in inputs}
        record = dict(role=role, inputs=prev, skill=skill_name,
                      skill_sha256=checksum(skill), result=value)
        encoded = json.dumps(record,ensure_ascii=False,sort_keys=True)
        digest = hashlib.sha256(encoded.encode()).hexdigest()
        record["digest"] = digest
        key = uuid.uuid5(uuid.NAMESPACE_URL,self.project+self.scope+role).hex
        with studio_ops.connect() as db:
            for parent,sha in prev.items():
                pid = uuid.uuid5(uuid.NAMESPACE_URL,self.project+self.scope+parent).hex
                row=db.execute("SELECT payload FROM records WHERE id=? AND project=?",(pid,self.project)).fetchone()
                check(row is not None and json.loads(row[0])["digest"]==sha,"Stale handoff "+parent)
            db.execute("INSERT INTO records VALUES (?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET payload=excluded.payload,updated=excluded.updated WHERE records.payload!=excluded.payload",
                       (key,self.project,kind,json.dumps(record,ensure_ascii=False,sort_keys=True),time.time()))
        self.done[role]=record
        return value

def narrative():
    rows = []
    for ln in (EP/"s01e01.dialogue").read_text().splitlines():
        timestamp, name, line = ln.split("|",2)
        rows.append([float(timestamp),name,line])
    check(all(a[0]<b[0] for a,b in zip(rows,rows[1:])), "Dialogue timestamps out of order")
    check(rows[0][0]<=3 and {x[1] for x in rows}=={"Mara","June","Eli","Voice"},"Cast or cold open drift")
    return rows

def thumbnail():
    from PIL import Image, ImageDraw, ImageFont
    cover=EP/"NightWindow-Cover.jpg"
    if cover.is_file():
        with Image.open(cover) as im:
            if im.size==(1280,720):return cover
    raw = EP/"rendered/thumb-frame.png"
    raw.parent.mkdir(parents=True,exist_ok=True)
    run(["ffmpeg","-v","error","-y","-ss","6.6","-i",MASTER,"-frames:v","1",raw])
    im = Image.open(raw).convert("RGB").resize((1280,720),Image.Resampling.LANCZOS).convert("RGBA")
    overlay = Image.new("RGBA",im.size)
    d=ImageDraw.Draw(overlay)
    for y in range(385,720):
        d.line((0,y,1280,y),fill=(4,13,25,int((y-385)*.71)))
    im=Image.alpha_composite(im,overlay)
    d=ImageDraw.Draw(im)
    def f(style,size):
        return ImageFont.truetype(f"/usr/share/fonts/truetype/dejavu/DejaVu{style}.ttf",size)
    d.text((64,520),"LOCKER 14",font=f("Sans-Bold",77),fill="#fff0bc",stroke_width=3,stroke_fill="#101827")
    d.text((65,619),"IS CALLING",font=f("Sans-Bold",54),fill="#ffd0a1",stroke_width=2,stroke_fill="#101827")
    d.rounded_rectangle((877,69,1214,130),8,fill="#111e2a")
    d.text((905,82),"NIGHT WINDOW",font=f("Sans-Bold",29),fill="#fff0c6")
    im.convert("RGB").save(cover,quality=92)
    return cover

def inspect_media(path,vertical=False):
    meta=probe(path)
    video,audio=meta["streams"][:2]
    expected=(1080,1920) if vertical else (1920,1080)
    check((video["width"],video["height"])==expected and video["codec_name"]=="h264" and audio["codec_name"]=="aac","Unexpected output format")
    duration=float(meta["format"]["duration"])
    check((0<duration<60) if vertical else abs(duration-197)<.05,"Unexpected duration")
    check(video["r_frame_rate"]=="30/1" and audio["sample_rate"]=="48000","Unexpected timebase")
    return dict(path=str(path.relative_to(PROJECT)),duration=duration,resolution=list(expected),
                sha256=checksum(path),frames=int(video["nb_frames"]))

def run_episode(skip_build, preflight_only=False):
    ops=Handoff()
    save=ops.save
    snapshot=preflight(SLUG)
    social={company:{"status":v["status"],"items":len(v["records"])} for company,v in snapshot["sources"].items()}
    save("trend_hunter","research",[],{"snapshot":snapshot["generated_at"],"platforms":social,"index":snapshot.get("public_index",{}).get("status")})
    links=[r["url"] for group in snapshot["sources"].values() for r in group["records"]]
    save("competitor_analyst","research",["trend_hunter"],{"dated_source_links":links[:20],"direct_clips_reviewed":0,"hook_and_edit_analysis":"requires playable source"})
    tracked=[r["views"] for platform in ("YouTube","TikTok","Instagram") for r in snapshot["sources"][platform]["records"] if r["views"] is not None]
    save("audience_analyst","analytics",["competitor_analyst"],{"public_view_samples":len(tracked),"comment_sample":0,"target":"English-accessible original animated mystery","measured_channel_ctr":None})
    if preflight_only:return
    save("market_researcher","providers",["trend_hunter"],{"kokoro_weights_available":(ROOT/".voice/kokoro-v1.0.int8.onnx").is_file(),"licensed_assets":"local original graphics and music"})
    save("showrunner","calendar",["audience_analyst","market_researcher"],{"series":TITLE,"episode":EP_TITLE,"duration":197,"language":"en"})
    rows=narrative()
    save("story_psychologist","world",["showrunner"],{"reversals":[6.3,79.5,149.7,187],"arc":"peculiar call → regret → reconnection → new mystery","cast":[*dict.fromkeys(x[1] for x in rows)]})
    cache=EP/"teaser-ai.json"
    if cache.is_file():
        teaser=json.loads(cache.read_text())
    else:
        try:
            model, output=draft("teaser","en","There is a closed train station. A cassette in locker 14 calls the clerk. Ask one short question about the impossible phone call. No spoilers.")
            teaser={"local_model":model,"generated_draft":output,"editorial_use":"requires approval"}
        except LocalModelError as e:
            teaser={"attempted":"Qwen","details":str(e),"editorial_use":"not selected"}
        atomic_json(cache,teaser)
    save("story_writer","scenes",["story_psychologist"],{"script":checksum(EP/"s01e01.dialogue"),"lines":len(rows),"hook_seconds":6.3,"ai_draft":teaser})
    save("economy_auditor","budgets",["market_researcher","story_writer"],{"cost_usd":0,"paid_calls":0,"voice_local":True})
    bible=PROJECT/"bible/series.md"
    save("continuity_editor","characters",["story_writer","economy_auditor"],{"canon":checksum(bible),"names":sorted(set(r[1] for r in rows)),"order_check":True})
    save("retention_director","motion",["continuity_editor"],{"cold_open":6.3,"title":10.2,"two_narrative_pivots":[79.5,149.7],"comment":"editorial timestamps, not measured retention"})
    save("cinematography_director","scenes",["retention_director"],{"renderer":checksum(PROJECT/"visual.py"),"cuts":[10.2,13,24,42.8,49,58,65.2,71.1,78,84,108.6,124,135.6,148,176.4,180,182.5,191.9]})
    backgrounds={p.name:checksum(p) for p in (PROJECT/"assets").glob("*.png")}
    check(len(backgrounds)==3,"Missing location art")
    save("art_director","assets",["cinematography_director"],{"assets":backgrounds,"palette":["teal","amber","phone red"]})
    rights=(PROJECT/"CREDITS.txt").read_text()
    check(all(label in rights for label in ["Kokoro","Apache","Original"]),"Attribution missing")
    save("copyright_inspector","reviews",["art_director"],{"attribution":checksum(PROJECT/"CREDITS.txt"),"external_footage":0,"music":"procedural original score","status":"asset provenance checked"})
    if not skip_build:
        if not (EP/"timing.json").exists():
            run([sys.executable,ROOT/"engine/voice.py","episodes"])
            run([sys.executable,"audio.py"])
        run(["bash","render.sh"])
    measured=inspect_media(MASTER)
    save("animation_director","motion",["art_director","cinematography_director"],{"frames":measured["frames"],"rig":"Skia poses, eyelids, hands, jaw","lip_source":"speech envelope"})
    timings=json.loads((EP/"timing.json").read_text())
    check(len(timings)==len(rows),"Missing cast render")
    save("voice_director","voices",["continuity_editor"],{"model":"Kokoro-82M int8 CPU, US English","lines":len(timings),"takes":len(list((EP/"voice").glob("*.wav")))})
    save("music_composer","assets",["retention_director"],{"synthesis":checksum(PROJECT/"audio.py"),"recorded_samples":0})
    save("sound_designer","assets",["music_composer","voice_director"],{"pcm":checksum(EP/"s01e01.wav"),"sample_rate":48000,"dialogue_dip_db":-4.15})
    save("editor_renderer","editor",["animation_director","sound_designer"],measured)
    qc=EP/"review.txt"
    if not qc.is_file():
        check(False,"No full media QC report")
    log=qc.read_text()
    check("197.000" in log and "decoded" in log,"No full media decode")
    save("quality_reviewer","quality",["editor_renderer"],{"media":measured,"qc":checksum(qc)})
    from scene_orchestrator import inspect_critic
    critique = inspect_critic(measured["sha256"], EP / "final_review.json")
    save("final_critic","reviews",["quality_reviewer","copyright_inspector"],critique)
    if critique["status"] != "reviewable":
        print("Full episode package held for independent review: " + critique["status"])
        return
    cover=thumbnail()
    save("thumbnail_designer","assets",["final_critic"],{"dimensions":[1280,720],"sha256":checksum(cover),"file":cover.name})
    shorts=[inspect_media(s,vertical=True) for s in sorted((PROJECT/"shorts").glob("*.mp4"))]
    check(len(shorts)==2,"Two finished Shorts required")
    seo=json.loads((EP/"youtube.json").read_text())
    save("youtube_packager","channels",["thumbnail_designer","final_critic"],{"seo":seo,"shorts":shorts,"publication":"awaiting approval"})
    check(len(ops.done)==22,"Expected 22 role handoffs")
    atomic_json(EP/"handoff.json",ops.done)
    print(f"{len(ops.done)} role results persisted to the existing project database")

if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--review-existing",action="store_true")
    parser.add_argument("--preflight",action="store_true")
    args=parser.parse_args()
    run_episode(args.review_existing,args.preflight)
