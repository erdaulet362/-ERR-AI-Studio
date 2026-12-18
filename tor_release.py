"""Publish a local review artifact into the existing studio project history."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

import foundation
import studio_ops
from local_models import LocalModelError, synthesize

STUDIO = Path(__file__).resolve().parent
EPISODE = STUDIO.parent / "projects/tor"


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def get_project():
    project = foundation.Project(
        title="ТӨР", language="kk", idea="Бизнес-драма, Алматы",
        rights="Original production. ISSAI KazakhTTS / Piper CC BY 4.0.",
    )
    # Resolve under a write lock so concurrent runs cannot create duplicate projects.
    with foundation.db() as conn:
        conn.execute("BEGIN IMMEDIATE")
        rows = conn.execute("SELECT id, payload FROM projects").fetchall()
        matches = [row["id"] for row in rows if json.loads(row["payload"])["title"] == project.title]
        if len(matches) > 1:
            raise RuntimeError("Ambiguous local project identity")
        if matches:
            return matches[0]
        import time
        import uuid
        project_id = uuid.uuid4().hex
        conn.execute("INSERT INTO projects VALUES(?,?,?)", (project_id, project.model_dump_json(), time.time()))
        return project_id


def evidence(project, kind, payload):
    for record in studio_ops.records(project):
        if record["kind"] == kind and record["payload"] == payload:
            return record["id"]
    return studio_ops.add(project, studio_ops.Record(kind=kind, payload=payload))["id"]


def check_models(project, run_new_probes):
    brief = "The wedding videographer has one tripod and three weddings booked at the same time. Ask how he can cover them, in a short teaser question."
    if not run_new_probes:
        for record in studio_ops.records(project):
            if record["kind"] == "providers" and record["payload"].get("version") == 3:
                return record["id"]
    job = studio_ops.enqueue(project, studio_ops.Job(kind="teaser", text=brief, language="en", model="auto"))
    for _ in range(12):
        studio_ops.tick()
        row = next(item for item in studio_ops.jobs(project) if item["id"] == job["id"])
        if row["state"] in ("completed", "failed"):
            break
    if row["state"] != "completed":
        raise RuntimeError("The local studio worker did not complete the real Qwen job")
    os.environ["RENDER"] = "1"
    voice_model, voice = synthesize("kk", "Бізде неше штатив бар?", 0, .94)
    wav_path = EPISODE / "episodes/v2/voice-probe.wav"
    with tempfile.NamedTemporaryFile(dir=wav_path.parent, delete=False) as f:
        f.write(voice)
    Path(f.name).replace(wav_path)
    for task, lang in [("script", "kk"), ("speech", "en")]:
        from local_models import select_model
        try:
            select_model(task, lang)
        except LocalModelError:
            continue
        raise RuntimeError("Unsupported model request did not fail closed")
    print("Qwen draft, pending editorial review:", row["result"])
    return evidence(project, "providers", {
        "version": 3, "budget_usd": 0, "qwen_job": job["id"],
        "draft": row["result"], "requires_review": True,
        "speech_model": voice_model, "wav_sha256": digest(wav_path),
    })


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--probe-models", action="store_true", help="Force fresh offline inference")
    parser.add_argument("--verify-existing", action="store_true", help="Use a previously verified master")
    args = parser.parse_args()
    master = EPISODE / "TOR-S01E01-v2.mp4"
    qa = EPISODE / "episodes/v2/QA.txt"
    project = get_project()
    sys.path.insert(0, str(STUDIO / "tools"))
    from trends import preflight
    snapshot = preflight("tor")
    research_id = evidence(project, "research", snapshot)
    if not args.verify_existing or not master.is_file() or not qa.is_file():
        subprocess.run(["bash", "upgrade.sh"], cwd=EPISODE, check=True)
    providers = check_models(project, args.probe_models)
    report = {
        "episode": 1, "revision": 2, "file": str(master.relative_to(STUDIO.parent)),
        "sha256": digest(master), "qa_sha256": digest(qa), "provider_record": providers, "research_record": research_id,
        "production_roles": ["economy_auditor", "sound_designer", "editor_renderer", "quality_reviewer"],
        "cached_video_segments": 7, "rerendered_segment": [151, 184], "published": False,
    }
    report["record"] = evidence(project, "quality", report)
    print(json.dumps(report, ensure_ascii=False, indent=2))

if __name__ == "__main__":
    main()
