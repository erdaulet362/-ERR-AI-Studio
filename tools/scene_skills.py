"""Select installed skills by role and declared stage capability."""
from pathlib import Path
import hashlib

EXTRA = {
    "trend_hunter": {"find-skills": "tool_discovery", "watch": "public_video"},
    "competitor_analyst": {"video-reference-learning": "public_video", "media-use": "public_video"},
    "audience_analyst": {"seed-studio": "audience_forecast"},
    "market_researcher": {"markitdown-local": "document_ingest", "grill-with-docs": "document_ingest"},
    "showrunner": {"grill-me": "unresolved_brief", "handoff": "handoff", "writing-for-agents": "new_role"},
    "story_writer": {"article-writing": "long_copy", "humanizer": "long_copy"},
    "art_director": {"frontend-design": "cover", "theme-factory": "cover"},
    "animation_director": {"hyperframes-animation": "hyperframes", "remotion-best-practices": "remotion"},
    "editor_renderer": {"hyperframes": "hyperframes", "hyperframes-cli": "hyperframes",
                        "hyperframes-registry": "hyperframes", "remotion-captions": "remotion"},
    "quality_reviewer": {"verification-before-completion": "decode", "diagnosing-bugs": "failure", "tdd": "failure"},
    "final_critic": {"code-review": "code_change", "ponytail-review": "code_change",
                     "improve-codebase-architecture": "architecture_change"},
    "thumbnail_designer": {"agent-browser": "browser_cover", "vercel-react-best-practices": "react"},
    "youtube_packager": {"copy-editing": "metadata"},
}
MODES = {"handoff", "cover", "decode", "browser_cover", "metadata"}


def route(root, studio, roles):
    dirs = [root / ".agents/skills", studio / ".agents/skills"]
    found = {p.parent.name: p for folder in dirs for p in folder.glob("*/SKILL.md")}
    mapped = {role: {"jms-" + role.replace("_", "-"): "role", **EXTRA.get(role,{})} for role in roles}
    expected = {name for items in mapped.values() for name in items}
    if expected != found.keys():
        raise ValueError(f"Unmapped or missing skills: {sorted(expected ^ found.keys())}")
    return {
        role: {name: {"mode": mode, "selected": mode in MODES | {"role"},
                      "sha256": hashlib.sha256(found[name].read_bytes()).hexdigest()}
               for name,mode in items.items()}
        for role,items in mapped.items()
    }
