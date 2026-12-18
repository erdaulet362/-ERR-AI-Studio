"""Read-only workspace check. Does not install, execute models, or use network."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import shutil

MODEL_SHA256 = "74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db"
MODEL_SOURCE = "https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/resolve/main/qwen2.5-0.5b-instruct-q4_k_m.gguf"


def inspect(studio, verify_weights=False):
    studio = Path(studio).resolve()
    workspace = studio.parent
    agents = sorted((workspace / ".codex/agents").glob("*.toml"))
    skills = sorted((workspace / ".agents/skills").glob("*/SKILL.md"))
    skills += sorted((studio / ".agents/skills").glob("*/SKILL.md"))
    names = [p.parent.name for p in skills]
    required = {
        "production.sh": studio / "production.sh",
        "tools/draft": studio / "tools/draft",
        "tools/offline": studio / "tools/offline",
        "tools/llama/llama-cli": studio / "tools/llama/llama-cli",
        "tools/llama/qwen.gguf": studio / "tools/llama/qwen.gguf",
    }
    missing = [key for key, path in required.items() if not path.is_file()]
    nonexecutable = [key for key in ("tools/draft", "tools/offline", "tools/llama/llama-cli")
                     if required[key].is_file() and not os.access(required[key], os.X_OK)]
    weights = required["tools/llama/qwen.gguf"]
    checksum = "missing" if not weights.is_file() else "not_checked"
    if weights.is_file() and verify_weights:
        with weights.open("rb") as stream:
            checksum = "matches_official" if hashlib.file_digest(stream, "sha256").hexdigest() == MODEL_SHA256 else "different"
    bwrap = shutil.which("bwrap") is not None
    report = {
        "agent_count": len(agents),
        "skill_count": len(names),
        "unique_skills": len(set(names)),
        "missing_role_skills": [p.stem for p in agents if "jms-" + p.stem.replace("_", "-") not in names],
        "missing_files": missing,
        "nonexecutable": nonexecutable,
        "bubblewrap_on_path": bwrap,
        "qwen_checksum": checksum,
        "official_qwen_source": MODEL_SOURCE,
        "official_qwen_sha256": MODEL_SHA256,
        "live_inference_verified": False,
    }
    report["preflight_ok"] = (len(agents) == 22 and len(names) == len(set(names)) == 51
                              and not report["missing_role_skills"] and not missing
                              and not nonexecutable and bwrap and checksum == "matches_official")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--studio", type=Path, default=Path(__file__).resolve().parents[1])
    parser.add_argument("--verify-weights", action="store_true")
    args = parser.parse_args()
    report = inspect(args.studio, args.verify_weights)
    print(json.dumps(report, indent=2))
    return 0 if report["preflight_ok"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
