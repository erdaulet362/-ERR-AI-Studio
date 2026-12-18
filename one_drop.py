"""One Drop Before Dawn through the current ERR-AI-Studio role store."""
from collections import Counter
from contextlib import closing
import argparse
import asyncio
import json
import os
from pathlib import Path
import subprocess
import sys
import uuid
import wave

import foundation
from model_tasks import ProductionModels
from night_release import Handoff, atomic_json, checksum, check
from scene_orchestrator import mcp_call
from scene_skills import route
from scene_recovery import safe
from production_cover import CANDIDATES, render_cover, spoiler_free_decision

STUDIO=Path(__file__).resolve().parent
ROOT=STUDIO.parent
PROJ=ROOT/"projects/one-drop"
EP=PROJ/"episodes"
MASTER=EP/"One-Drop-Before-Dawn.mp4"

# Prompts stay advisory until the corresponding artifact passes factual checks.
# Technical stages use FFmpeg, Skia, sample counters and checksum validation.
def workflow(advisory_only):
    models=ProductionModels(EP/"model-cache")
    spec=foundation.Project(title="One Drop Before Dawn",language="en",
                            idea="A gardener and a mechanic improvise a one-drop watering system at dawn.")
    project_id=uuid.uuid5(uuid.NAMESPACE_URL,"err-ai-studio/projects/one-drop").hex
    with closing(foundation.db()) as db,db:
        db.execute("INSERT OR IGNORE INTO projects VALUES(?,?,strftime('%s','now'))",(project_id,spec.model_dump_json()))
    handoff=Handoff(scope="/one-drop/", project=project_id)
    notes={}
    skills=route(ROOT,STUDIO,[p.stem for p in (ROOT/".codex/agents").glob("*.toml")])
    def stage(role,kind,deps,artifact,task=None,brief=None):
        upstream=[]
        facts={}
        for dep in deps:
            record=handoff.done[dep]
            model=record["result"].get("model",{})
            choice=model.get("text") if model.get("quality")=="validated_choice" else None
            upstream.append((dep,record["digest"],choice))
            for field in ("duration","takes","captions","decoded_frames","observed_clips"):
                value=record["result"]["artifact"].get(field)
                if type(value) in (int,float) and value==int(value) and 0<=value<=1000000:
                    facts[field]=int(value)
        if task:
            try:
                notes[role]=models.execute(role,task,brief or "",upstream=upstream,facts=sorted(facts.items()))
            except (OSError,subprocess.SubprocessError,ValueError) as exc:
                notes[role]={"backend":"blocked","code":type(exc).__name__,"reason":safe(str(exc))}
        val={"artifact":artifact,"selected_skills":[k for k,v in skills[role].items() if v["selected"]],
             "execution":"model_advisory_and_code" if notes.get(role,{}).get("text") else "deterministic_handler"}
        if role in notes:val["model"]=notes[role]
        handoff.save(role,kind,deps,val)
    research=asyncio.run(mcp_call("research_snapshot"))
    signals=", ".join(f"{name} {data['status']}: {data['count']}" for name,data in research["sources"].items())
    seed="Original rooftop greenhouse short. A broken timer, two gardeners, a dew drop, a flower opens at dawn."
    stage("trend_hunter","research",[],research,"State one editorial use for this source snapshot and one limitation.",signals)
    stage("competitor_analyst","research",["trend_hunter"],{"observed_clips":0},
          "Suggest a generic shot device we can test independently without claiming it came from a viewed clip.",seed)
    stage("audience_analyst","analytics",["trend_hunter"],{"owned_channel_metrics":None},
          "Give one clarity check for an international English-speaking audience.",seed)
    stage("market_researcher","providers",["trend_hunter"],{"local":["Qwen","Kokoro"],"cost":0},
          "Name one constraint for an offline production with a still background and two rigged characters.",seed)
    stage("showrunner","calendar",["market_researcher","audience_analyst"],{"duration":42,"language":"en"},
          "Write a one-line premise that links the water problem to a human decision.",seed)
    stage("story_psychologist","world",["showrunner"],{"characters":["Iona","Sol"]},
          "Find one meaningful contrast between the impatient gardener and the observant mechanic.",seed)
    lines=json.loads((EP/"lines.json").read_text())
    dialogue=" ".join(f"{actor}: {line}" for _,actor,line in lines)
    stage("story_writer","scenes",["story_psychologist"],{"dialogue":lines,"script_sha256":checksum(EP/"dialogue.tsv")},
          "Give one original optional alternate reply. Six supplied lines remain the timed editorial version.",dialogue)
    stage("economy_auditor","budgets",["market_researcher"],{"budget_usd":0,"paid_calls":0})
    timings=json.loads((EP/"timing.json").read_text())
    check([(r[0],r[1]) for r in lines]==[(r[0],r[2]) for r in timings],"Dialogue/timing drift")
    stage("continuity_editor","characters",["story_writer"],{"takes":len(timings),"speakers":sorted(set(r[1] for r in lines))},
          "Check whether anyone contradicts the premise.",seed+" "+dialogue)
    stage("retention_director","motion",["story_writer","competitor_analyst"],{"hook_at":3,"data":"editorial only"},
          "Give one edit cue for the wait before the drop falls. Avoid analytics claims.",seed)
    stage("cinematography_director","scenes",["retention_director"],{"shot_starts":[0,2.68,8.65,13.8,19.9,23.55,29.4,33.8,39.4]},
          "Describe one motivated close-up.",seed)
    stage("art_director","assets",["cinematography_director"],{a.name:checksum(a) for a in sorted((PROJ/"assets").glob("*.png"))},
          "Describe the colour progression from predawn to sunrise in 15 words.",seed)
    stage("copyright_inspector","reviews",["art_director"],{"credits":checksum(PROJ/"CREDITS.txt"),"source_documents":"local original files"})
    stage("animation_director","motion",["art_director","cinematography_director"],{"renderer":"Skia","jaw_drive":"waveform envelope"},
          "Name the most important readable movement in this story.",seed)
    def pcm(path,channels):
        with wave.open(str(path)) as stream:
            check(stream.getframerate()==48000 and stream.getnchannels()==channels,"PCM layout mismatch")
            return stream.getnframes()
    stage("voice_director","voices",["continuity_editor"],{"backend":"Kokoro-82M","samples":[pcm(p,1) for p in sorted((EP/"voice").glob("*.wav"))]},
          "Choose one performance direction for Iona's last line.",dialogue)
    stage("music_composer","assets",["retention_director"],{"stem_sha256":checksum(EP/"music.wav")},
          "Describe a sparse musical gesture on the dawn reveal.",seed)
    stage("sound_designer","assets",["voice_director","music_composer"],{"events":json.loads((EP/"events.json").read_text()),
          "stems":{k:pcm(EP/(k+".wav"),2) for k in ("voice","ambience","music","sfx")}})
    if advisory_only:
        atomic_json(EP/"advisory.json",{"roles":handoff.done,"model_advice":notes})
        print(f"Prepared {len(handoff.done)} stages and {len(notes)} advisory results.")
        return
    media=asyncio.run(mcp_call("probe_scene",project="one-drop"))
    check(media["sha256"]==checksum(MASTER) and media["duration"]==42,"MCP media identity or duration mismatch")
    stage("editor_renderer","editor",["animation_director","sound_designer","economy_auditor"],media)
    v,a,s=media["streams"]
    check([v["width"],v["height"],v["avg_frame_rate"],v["nb_frames"],a["sample_rate"],s["codec_name"]]==[1920,1080,"30/1","1260","48000","mov_text"],
          "Media contract mismatch")
    captions=subprocess.check_output(["ffmpeg","-v","error","-i",MASTER,"-map","0:s:0","-f","srt","-"],text=True)
    check(captions.split()==(EP/"captions.srt").read_text().split(),"Subtitle drift")
    qa=EP/"qa.log"
    qa_hash=EP/"qa-master.sha256"
    if not qa.is_file() or not qa_hash.is_file() or qa_hash.read_text().strip()!=media["sha256"]:
        with qa.with_suffix(".part").open("w") as f:
            subprocess.run(["ffmpeg","-hide_banner","-nostats","-xerror","-i",MASTER,
                "-vf","scale=160:90,freezedetect=n=-55dB:d=2","-af","ebur128=peak=true","-f","null","-"],
                stderr=f,check=True,timeout=90)
        qa.with_suffix(".part").replace(qa)
        qa_hash.write_text(media["sha256"]+"\n")
    check("freeze_start" not in qa.read_text(),"Sustained visual freeze")
    stage("quality_reviewer","quality",["editor_renderer"],{"decoded_frames":1260,"captions":6,"qa_sha256":checksum(qa)},
          "State which limits remain after a decode, stream and caption comparison.",
          "Verified 1260 frames and 6 English captions. No listening study or measured phoneme sync.")
    critique=EP/"final_review.json"
    verdict={"status":"pending independent reviewer"}
    if critique.is_file():
        row=json.loads(critique.read_text())
        if row["sha256"]!=media["sha256"]:
            verdict={"status":"held: independent review is for a different MP4"}
        elif row.get("findings") and row.get("verdict") in {"needs_changes","reviewable"}:
            verdict={"status":row["verdict"],"sha256":checksum(critique)}
        else:
            verdict={"status":"held: incomplete independent review"}
    stage("final_critic","reviews",["quality_reviewer","copyright_inspector"],verdict)
    cover_decision=models.execute("thumbnail_designer",
        "Choose a spoiler-free frame for the cover of a story about saving a plant.",
        "A: Gardener sees the failed watering system before sunrise. B: Glowing flower at the resolution. Choose A or B.",
        choice=True, experiment="cover-ab-v1",
        upstream=tuple((dep,handoff.done[dep]["digest"],None) for dep in ("art_director","editor_renderer")))
    choice,cover_decision=spoiler_free_decision(cover_decision)
    cover_path=EP/"cover-model.jpg"
    receipt=EP/"cover-model.json"
    inputs={"master_sha256":media["sha256"],"choice":choice,
            "renderer_sha256":checksum(STUDIO/"tools/production_cover.py")}
    saved=json.loads(receipt.read_text()) if receipt.is_file() else {}
    if not cover_path.is_file() or saved.get("inputs")!=inputs or saved.get("cover_sha256")!=checksum(cover_path):
        render_cover(MASTER,cover_path,choice)
        saved={"inputs":inputs,"cover_sha256":checksum(cover_path)}
        atomic_json(receipt,saved)
    notes["thumbnail_designer"]=cover_decision
    stage("thumbnail_designer","assets",["art_director","editor_renderer"],
        {**saved,"frame_seconds":CANDIDATES[choice],"cover":cover_path.name,
         "decision_model":cover_decision["model"],"decision_quality":cover_decision["quality"],"decision_prompt_sha256":cover_decision["prompt_sha256"]})
    stage("youtube_packager","channels",["thumbnail_designer","final_critic"],{"title":"One Drop Before Dawn","cover":cover_path.name,"cover_sha256":saved["cover_sha256"],"published":False},
          "Write an honest one-sentence description without giving away the final image.",seed)
    check(len(handoff.done)==22,"Missing production stages")
    atomic_json(EP/"handoff.json",{"roles":handoff.done,"skills_routed":sum(map(len,skills.values())),
        "model_calls":sum(1 for n in notes.values() if n.get("text")),
        "fresh_in_this_run":sum(1 for n in notes.values() if n.get("text") and not n["cache_hit"]),
        "hooks":["preflight.mcp_cached_research","post_render.mcp_probe_scene","post_render.subtitle_and_decode_gate","packaging.model_selected_cover","packaging.approval_hold"]})
    print(f"22 roles, {sum(bool(n.get('text')) for n in notes.values())} validated model response records.")

if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--advice",action="store_true")
    workflow(parser.parse_args().advice)
