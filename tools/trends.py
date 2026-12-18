"""Small, public-source research pass for the four existing production roles."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
import argparse
import hashlib
import http.client
import json
from pathlib import Path
import re
import tempfile
from urllib.parse import quote, urlencode, urlsplit
from urllib.request import Request, urlopen
import xml.etree.ElementTree as ET

STUDIO = Path(__file__).resolve().parents[1]
USERS = {"tor": {"topic": "Алматы свадьба бюджет Казахстан", "tag": "алматы", "language": "kk"},
         "lake": {"topic": "Kazakhstan animation short film", "tag": "animation", "language": "kk"},
         "night-window": {"topic": "animated short film visual storytelling", "tag": "animation", "language": "en"}}
LIMIT = 3_000_000
PUBLIC_DOMAINS = {"www.youtube.com", "www.tiktok.com", "www.instagram.com", "news.google.com", "trends.google.com"}
FIELDS = {"YouTube": ("viewCount", "videoViewCount"), "TikTok": ("playCount",), "Instagram": ("video_view_count", "video_play_count")}


def source_urls(project, days):
    brief = USERS[project]
    return {
        "YouTube": "https://www.youtube.com/results?" + urlencode({"search_query": brief["topic"]}),
        "TikTok": "https://www.tiktok.com/tag/" + quote(brief["tag"]),
        "Instagram": "https://www.instagram.com/explore/tags/" + quote("almaty" if project == "tor" else brief["tag"]) + "/",
        "Google News": "https://news.google.com/rss/search?" + urlencode({"q": f'{brief["topic"]} when:{days}d', "hl": "en" if project == "night-window" else "ru", "gl": "US" if project == "night-window" else "KZ", "ceid": "US:en" if project == "night-window" else "KZ:ru"}),
        "Google Trends": "https://trends.google.com/trending/rss?geo=" + ("US" if project == "night-window" else "KZ"),
    }


def fetch(url):
    assert urlsplit(url).hostname in PUBLIC_DOMAINS
    request = Request(url, headers={"User-Agent": "Mozilla/5.0", "Accept": "text/html, application/xml, */*"})
    with urlopen(request, timeout=12) as response:
        if urlsplit(response.url).hostname not in PUBLIC_DOMAINS:
            raise ValueError("Off-domain redirect")
        body = response.read(LIMIT + 1)
        if len(body) > LIMIT:
            raise ValueError("Response exceeds size limit")
        return body, response.url, response.status


def date_value(value):
    if type(value) in (int, str) and str(value).isdigit() and len(str(value)) == 10:
        return datetime.fromtimestamp(int(value), timezone.utc)
    if isinstance(value, str):
        try:
            when = datetime.fromisoformat(value.replace("Z", "+00:00"))
            return when if when.tzinfo else when.replace(tzinfo=timezone.utc)
        except ValueError:
            try:
                return parsedate_to_datetime(value)
            except (ValueError, TypeError):
                return None
    return None


def within(value, now, days):
    date = date_value(value)
    return date if date and now - timedelta(days=days) <= date <= now + timedelta(seconds=90) else None


def integer(value):
    return int(value) if type(value) is int and value >= 0 or isinstance(value, str) and value.isdecimal() and len(value) < 16 else None


def social_items(platform, body, now, days):
    # Only extract explicit public metadata. Relative timestamps, abbreviations
    # and arbitrary integers in HTML do not qualify as dated statistics.
    raw = body.decode("utf-8", errors="replace")
    scripts = re.findall(r'<script\b[^>]*(?:type="application/(?:ld\+json|json)"|id="__UNIVERSAL_DATA_FOR_REHYDRATION__")[^>]*>(.*?)</script>', raw, re.S)
    match = re.search(r"\bytInitialData\s*=\s*(\{)", raw)
    documents = []
    if match:
        try:
            documents.append(json.JSONDecoder().raw_decode(raw[match.start(1):])[0])
        except ValueError:
            pass
    for script in scripts:
        try:
            documents.append(json.loads(script))
        except ValueError:
            pass
    stack = documents
    results = {}
    while stack and len(results) < 25:
        obj = stack.pop()
        if isinstance(obj, list):
            stack.extend(obj)
            continue
        if not isinstance(obj, dict):
            continue
        stack.extend(obj.values())
        timestamp = obj.get("uploadDate") or obj.get("publishDate") or obj.get("createTime") or obj.get("taken_at")
        date = within(timestamp, now, days)
        if not date:
            continue
        url = obj.get("url") or obj.get("mainEntityOfPage")
        video_id = obj.get("videoId")
        if platform == "YouTube" and isinstance(video_id, str) and re.fullmatch(r"[\w-]{11}", video_id):
            url = "https://www.youtube.com/watch?v=" + video_id
        short = obj.get("shortcode")
        if platform == "Instagram" and isinstance(short, str) and re.fullmatch(r"[\w-]{5,20}", short):
            url = f"https://www.instagram.com/reel/{short}/"
        author = obj.get("author")
        post = obj.get("id")
        if platform == "TikTok" and isinstance(author, dict) and isinstance(author.get("uniqueId"), str) and str(post).isdigit() and re.fullmatch(r"[\w.]{1,50}", author["uniqueId"]):
            url = f'https://www.tiktok.com/@{author["uniqueId"]}/video/{post}'
        if not isinstance(url, str):
            continue
        pattern = {"YouTube": r"https://www\.youtube\.com/watch\?v=[\w-]{11}", "TikTok": r"https://www\.tiktok\.com/@[\w.]+/video/\d+", "Instagram": r"https://www\.instagram\.com/(?:reel|p)/[\w-]+/?"}[platform]
        if not re.fullmatch(pattern, url):
            continue
        stats = obj.get("stats") if isinstance(obj.get("stats"), dict) else obj
        views = next((v for k in FIELDS[platform] if (v := integer(stats.get(k))) is not None), None)
        if views is None:
            count = obj.get("interactionStatistic", [])
            for entry in count if isinstance(count, list) else [count]:
                if isinstance(entry, dict) and "WatchAction" in str(entry.get("interactionType", "")):
                    views = integer(entry.get("userInteractionCount"))
        copy = obj.get("desc") or obj.get("description") or obj.get("name") or obj.get("title")
        if not isinstance(copy, str):
            copy = None
        results[url] = dict(url=url, published_at=date.isoformat(), views=views,
                            comments_count=integer(stats.get("commentCount")),
                            public_comment_text=None, caption_or_title=copy[:380] if copy else None)
    return sorted(results.values(), key=lambda x: (x["views"] is not None, x["views"] or 0), reverse=True)


def rss_items(body, now, days):
    if b"<!DOCTYPE" in body.upper() or b"<!ENTITY" in body.upper():
        raise ValueError("Unexpected XML declarations")
    root = ET.fromstring(body)
    items = []
    for item in root.findall(".//item"):
        date = within(item.findtext("pubDate"), now, days)
        title, url = item.findtext("title"), item.findtext("link")
        if date and title and url and url.startswith("https://"):
            items.append(dict(title=title[:350], url=url, source_label=item.findtext("source"),
                              published_at=date.isoformat(), views=None))
    return items[:80]


def collect(name, url, now, days):
    try:
        body, final_url, status = fetch(url)
        entries = social_items(name, body, now, days) if name in FIELDS else rss_items(body, now, days)
        return dict(url=url, resolved_url=final_url, http_status=status, fetched_at=now.isoformat(),
                    sha256=hashlib.sha256(body).hexdigest(), status="observed" if entries else "no_dated_evidence",
                    records=entries)
    except (OSError, ValueError, ET.ParseError, http.client.HTTPException) as exc:
        return dict(url=url, fetched_at=now.isoformat(), status="unavailable",
                    reason=str(exc)[:120], records=[])


def atomic_json(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as stream:
        json.dump(data, stream, indent=2, ensure_ascii=False)
    Path(stream.name).replace(path)


def preflight(project, days=30, refresh=False):
    if not 7 <= days <= 30:
        raise ValueError("Research window must be 7–30 days")
    now = datetime.now(timezone.utc)
    cache = STUDIO / "runtime/research" / f"{project}-{days}.json"
    key = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()
    if cache.is_file() and not refresh:
        try:
            data = json.loads(cache.read_text())
            age = now - datetime.fromisoformat(data["generated_at"])
            if data.get("revision") == key and timedelta(0) <= age < timedelta(hours=6):
                return data
        except (ValueError, KeyError):
            pass
    urls = source_urls(project, days)
    with ThreadPoolExecutor(max_workers=5) as pool:
        jobs = {name: pool.submit(collect, name, url, now, days) for name, url in urls.items()}
        sources = {name: job.result() for name, job in jobs.items()}
    data = dict(project=project, days=days, generated_at=now.isoformat(),
                revision=key, window_start=(now - timedelta(days=days)).isoformat(), cost_usd=0,
                sources=sources,
                roles={
                    "trend_hunter": "Read dated records; distinguish local search signals from platform trends.",
                    "competitor_analyst": "Use linked examples only. A video title does not verify its hook or plot.",
                    "audience_analyst": "Use measured views and accessible comments; no demographic inference from counts.",
                    "story_writer": "Write original material using the project bible and verified signals. Mark hypotheses.",
                })
    from reach_sources import agent_reach_index, annotate_snapshot
    data["public_index"] = agent_reach_index(project, now, days)
    annotate_snapshot(data)
    atomic_json(cache, data)
    return data


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("project", choices=USERS)
    parser.add_argument("--days", type=int, default=30)
    parser.add_argument("--refresh", action="store_true")
    args = parser.parse_args()
    data = preflight(args.project, args.days, args.refresh)
    for name, source in data["sources"].items():
        print(name, source["status"], len(source["records"]), source.get("reason", ""))
