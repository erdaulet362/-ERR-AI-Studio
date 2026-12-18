"""Explicit, idempotent download of the official local Qwen weights.

No API credentials, package installation, model execution or automatic retries.
Run from an authorized setup environment with HTTPS access to Hugging Face.
"""
import argparse
import hashlib
from pathlib import Path
import shutil
import subprocess
import tempfile

from workspace_preflight import MODEL_SHA256

STUDIO = Path(__file__).resolve().parents[1]
SOURCE = ("https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/"
          "resolve/872f8a96064a1242ac3a3359cad77c3042548405/"
          "qwen2.5-0.5b-instruct-q4_k_m.gguf")
MAX_BYTES = 600_000_000


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def restore(target, download):
    target = Path(target)
    if target.is_symlink():
        raise ValueError("Refusing symlink target")
    if target.exists():
        if target.is_file() and digest(target) == MODEL_SHA256:
            return "already_verified"
        raise ValueError("Existing model differs; retained unchanged")
    if not download:
        return "download_required"
    target.parent.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(target.parent).free < 1_000_000_000:
        raise ValueError("Insufficient free disk space (need at least 1 GB)")
    curl = shutil.which("curl")
    if not curl:
        raise ValueError("curl is unavailable")
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        pending = Path(tmp) / "weights.gguf"
        subprocess.run([
            curl, "-q", "--fail", "--silent", "--show-error", "--location",
            "--proto", "=https", "--proto-redir", "=https",
            "--max-redirs", "5", "--connect-timeout", "20",
            "--max-time", "900", "--max-filesize", str(MAX_BYTES),
            "--output", str(pending), SOURCE,
        ], check=True)
        if pending.stat().st_size > MAX_BYTES or digest(pending) != MODEL_SHA256:
            raise ValueError("Downloaded weights failed integrity verification")
        # Do not replace a file another setup process created while downloading.
        target.hardlink_to(pending)
    return "restored_verified"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--download", action="store_true",
                        help="Explicitly permit one official weight download")
    args = parser.parse_args()
    try:
        result = restore(STUDIO / "tools/llama/qwen.gguf", args.download)
    except (ValueError, OSError, subprocess.SubprocessError) as exc:
        print("blocked:", type(exc).__name__)
        return 2
    print(result)
    return 0 if result != "download_required" else 2


if __name__ == "__main__":
    raise SystemExit(main())
