"""Minimal GitHub channel from Panniantong/Agent-Reach, MIT (third_party/).
Only the three pure functions below. No credential lookup, CLI or browser."""
from typing import Any,Optional
from urllib.parse import urlencode
import json
import httpx
def make_item(
    *,
    title: Optional[str] = None,
    url: Optional[str] = None,
    author: Optional[str] = None,
    published_at: Optional[str] = None,
    text: Optional[str] = None,
    raw: Any = None,
) -> dict:
    """One normalized item. Missing fields are null; `raw` keeps upstream data."""
    return {
        "title": title or None,
        "url": url or None,
        "author": author or None,
        "published_at": published_at or None,
        "text": text or None,
        "raw": raw,
    }

def _repo_item(repo: dict, readme: str | None = None) -> dict:
    return make_item(
        title=repo.get("full_name"),
        url=repo.get("html_url"),
        author=(repo.get("owner") or {}).get("login"),
        published_at=repo.get("created_at"),
        text=readme or repo.get("description"),
        raw={
            k: repo.get(k)
            for k in ("description", "stargazers_count", "forks_count", "language",
                      "topics", "pushed_at", "open_issues_count", "archived")
        }
        | {"license": (repo.get("license") or {}).get("spdx_id")},
    )

def _search(get, query: str, limit: int, timeout: float) -> list:
    path = "/search/repositories?" + urlencode({"q": query, "per_page": limit})
    data = json.loads(get(path, timeout))
    return [_repo_item(r) for r in data.get("items", [])[:limit]]

def repos(query):
 def get(path,timeout):
  r=httpx.get('https://api.github.com'+path,timeout=timeout,headers={'Accept':'application/vnd.github+json'})
  r.raise_for_status()
  return r.content
 return _search(get,query,5,12)
