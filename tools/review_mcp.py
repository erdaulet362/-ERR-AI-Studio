"""Read-only MCP server for local Night Window review artifacts."""
import hashlib
import json
from pathlib import Path
import subprocess

from mcp.server.fastmcp import FastMCP

STUDIO = Path(__file__).resolve().parents[1]
REVIEW = STUDIO.parent / "projects/night-window/review"
server = FastMCP("ERR local scene review")


@server.tool()
def probe_scene(project: str = "night-window") -> dict:
    """Read the encoded review scene streams and SHA-256 from disk."""
    paths = {"night-window": REVIEW/"NightWindow-Scene.mp4",
             "one-drop": STUDIO.parent/"projects/one-drop/episodes/One-Drop-Before-Dawn.mp4"}
    if project not in paths:
        raise ValueError("Project is outside the local media allowlist")
    path = paths[project]
    with path.open("rb") as f:
        digest = hashlib.file_digest(f, "sha256").hexdigest()
    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(path)],
        check=True, capture_output=True, text=True, timeout=15,
    )
    data = json.loads(probe.stdout)
    return {"sha256": digest, "duration": float(data["format"]["duration"]),
            "streams": [{key: stream.get(key) for key in (
                "codec_type", "codec_name", "width", "height", "avg_frame_rate",
                "nb_frames", "channels", "sample_rate"
            )} for stream in data["streams"]]}


@server.tool()
def research_snapshot(snapshot: str | None = None) -> dict:
    """Return availability and counts from the most recent cached public research."""
    directory = (STUDIO / "runtime/research").resolve()
    path = Path(snapshot).resolve() if snapshot else directory / "night-window-30.json"
    if path.parent != directory or path.suffix != ".json":
        raise ValueError("Research snapshot must be a local JSON in runtime/research")
    try:
        data = json.loads(path.read_text())
    except (OSError, json.JSONDecodeError) as exc:
        return {"incident": {"code": type(exc).__name__, "message": str(exc),
                             "location": f"{Path(__file__).name}:research_snapshot"}}
    return {"generated_at": data["generated_at"], "days": data["days"],
            "sources": {name: {"status": info["status"], "count": len(info["records"])}
                        for name, info in data["sources"].items()},
            "index_candidates": len(data.get("public_index", {}).get("records", []))}


if __name__ == "__main__":
    server.run(transport="stdio")
