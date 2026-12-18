"""Reviewed MIT components from Agent Reach and Last30Days for public research.

Native Agent Reach Exa runs only a fixed public topic query on the keyless
hosted search index. Index hits are candidates even with a publication date.
Last30Days scores dated records from the direct-source and index routes.
"""
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import re
import sys
from urllib.parse import parse_qs, urlsplit

VENDOR = Path(__file__).resolve().parent / "reach_vendor"
# Vendored namespaces are specific to this integration. Resolve them from the pinned tree.
sys.path.insert(0, str(VENDOR))
from agent_reach.channels.web import WebChannel
from agent_reach.utils.url import host_matches, normalize_public_http_url
from agent_reach.runtime.result import RATE_LIMITED, ReachError
from last30days_dates import get_date_confidence, get_date_range, recency_score

VERSIONS = {
    "agent_reach": "1.6.2@3bf3f00078d32d023b3ee150906e7cd006312e8a",
    "last30days": "4.10.0@4e163138160f538ed4b2d13b0342d17df128ed87",
}
TOPICS = {
    "tor": "wedding videography Kazakhstan Almaty",
    "lake": "Kazakhstan Kazakh-language original animation animated short film",
    "night-window": "English animated microfiction surreal mystery animated short",
}
VIDEO_ID = re.compile(r"[A-Za-z0-9_-]{11}\Z")
SHORTCODE = re.compile(r"/(?:reel|p)/[\w-]+/?\Z")
TIKTOK_VIDEO = re.compile(r"/@[\w.]+/video/\d+/?\Z")


def platform_video(value):
    """Only return a recognized public post URL. Skip channel and profile hits."""
    try:
        url = normalize_public_http_url(value)
    except ValueError:
        return None
    parsed = urlsplit(url)
    if parsed.scheme != "https" or parsed.port not in (None, 443):
        return None
    if host_matches(url, "youtube.com") and parsed.path == "/watch":
        ids = parse_qs(parsed.query).get("v") or []
        if len(ids) == 1 and VIDEO_ID.fullmatch(ids[0]):
            return "YouTube", f"https://www.youtube.com/watch?v={ids[0]}"
    if host_matches(url, "instagram.com") and SHORTCODE.fullmatch(parsed.path):
        return "Instagram", "https://www.instagram.com" + parsed.path
    if host_matches(url, "tiktok.com") and TIKTOK_VIDEO.fullmatch(parsed.path):
        return "TikTok", "https://www.tiktok.com" + parsed.path
    return None


def agent_reach_index(project, now, days=30):
    """Actual Exa public-index discovery. Never fetch a blocked target via a proxy."""
    public_topic = TOPICS.get(project)
    if not public_topic:
        return {"status": "unconfigured", "records": []}
    start, end = get_date_range(days, now.date().isoformat())
    query = f"site:youtube.com OR site:tiktok.com OR site:instagram.com {public_topic} {now.strftime('%B %Y')}"
    try:
        hits = WebChannel()._exa_search(query=query, limit=5, timeout=9)
    except ReachError as exc:
        # A hosted backend error must remain separate from a successful zero-result window.
        return {"status": "rate_limited" if exc.code == RATE_LIMITED else "unavailable",
                "reason": exc.code, "records": []}
    except (OSError, ValueError, RuntimeError) as exc:
        return {"status": "unavailable", "reason": type(exc).__name__, "records": []}
    selected = {}
    rejected = []
    reviewed_candidates = 0
    for item in hits:
        target = platform_video(item.get("url"))
        if not target:
            continue
        reviewed_candidates += 1
        platform, url = target
        reported_date = item.get("published_at")
        if get_date_confidence(reported_date, start, end) != "high":
            rejected.append({"platform": platform, "url": url, "index_date": reported_date})
            continue
        selected[url] = {
            "platform": platform,
            "url": url,
            "published_at": reported_date,
            "title": str(item.get("title") or "")[:240] or None,
            "query_index": "Agent Reach / Exa",
            "verification": "index_candidate_only",
            "views": None,
            "comments_count": None,
            "public_comment_text": None,
            "recency_score": recency_score(reported_date, days, end),
        }
    raw_digest = hashlib.sha256(json.dumps(hits, ensure_ascii=False, sort_keys=True).encode()).hexdigest()
    return {
        "status": "indexed_candidates" if selected else "no_dated_candidates",
        "fetched_at": now.isoformat(),
        "backend": "Agent Reach keyless hosted Exa search",
        "raw_response_sha256": raw_digest,
        "total_index_hits": len(hits),
        "video_candidates_checked": reviewed_candidates,
        "out_of_window_or_undated": rejected,
        "records": sorted(selected.values(), key=lambda row: row["recency_score"], reverse=True),
    }


def annotate_snapshot(snapshot):
    """Add Last30Days scores only to dated observations; existing source text is untouched."""
    fresh = datetime.fromisoformat(snapshot["generated_at"]).astimezone(timezone.utc)
    days = snapshot["days"]
    start, end = get_date_range(days, fresh.date().isoformat())
    snapshot["research_modules"] = VERSIONS.copy()
    snapshot["index_window"] = {"start_date": start, "end_date": end, "tz": "UTC"}
    for source in snapshot["sources"].values():
        for row in source["records"]:
            published = row.get("published_at")
            row["date_confidence"] = get_date_confidence(published, start, end)
            row["recency_score"] = recency_score(published, days, end)
    return snapshot


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", choices=TOPICS)
    parser.add_argument("--days", type=int, default=30, choices=range(7, 31))
    args = parser.parse_args()
    print(json.dumps(agent_reach_index(args.project, datetime.now(timezone.utc), args.days),
                     indent=2, ensure_ascii=False))
