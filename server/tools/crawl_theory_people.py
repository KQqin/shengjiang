"""抓人民网理论频道正文进待检库。统一走 http，避开坏证书。"""

from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path
from urllib.parse import urljoin, urlparse, urlunparse

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agent.web_agent import WebAgent

SEEDS = [
    "http://theory.people.com.cn/",
    "http://theory.people.com.cn/GB/index.html",
]
ARTICLE_RE = re.compile(r"/n1/20\d{2}/\d{4}/c\d+-\d+\.html$", re.I)
UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Accept-Language": "zh-CN,zh;q=0.9",
}
SKIP_ARTICLE = ("思维导图", "一图学习")


def to_http(url: str) -> str:
    parts = urlparse(url)
    host = (parts.hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]
    path = parts.path or "/"
    return urlunparse(("http", host, path, "", "", ""))


def collect(client: httpx.Client) -> list[tuple[str, str]]:
    found: dict[str, str] = {}
    queue = list(SEEDS)
    seen_pages = set()
    while queue and len(seen_pages) < 8:
        seed = queue.pop(0)
        if seed in seen_pages:
            continue
        seen_pages.add(seed)
        try:
            page = client.get(seed)
        except Exception:
            continue
        if page.status_code >= 400:
            continue
        for href, raw in re.findall(r"<a[^>]+href=[\"']([^\"']+)[\"'][^>]*>(.*?)</a>", page.text, re.I | re.S):
            title = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", raw)).strip()
            absu = urljoin(str(page.url), html.unescape(href))
            host = (urlparse(absu).hostname or "").lower()
            if "theory.people.com.cn" not in host:
                continue
            http_url = to_http(absu)
            if ARTICLE_RE.search(urlparse(http_url).path or ""):
                if any(mark in title for mark in SKIP_ARTICLE):
                    continue
                found[http_url] = title or http_url
                continue
            # enqueue a few list pages linked from home
            path = urlparse(http_url).path or ""
            if path.endswith("/index.html") or re.search(r"/GB/\d+/$", path):
                if http_url not in seen_pages and len(queue) < 12:
                    queue.append(http_url)
    return sorted(found.items(), key=lambda item: item[0], reverse=True)


def main() -> int:
    client = httpx.Client(timeout=30, follow_redirects=True, headers=UA, verify=False)
    articles = collect(client)
    print(f"articles={len(articles)}")
    for url, title in articles[:8]:
        print("sample", title[:60], url)
    agent = WebAgent()
    summary = {
        "articles": len(articles),
        "ok": 0,
        "stored": 0,
        "skipped": 0,
        "dropped": 0,
        "failed": 0,
        "results": [],
    }
    for url, title in articles:
        result = agent.ingest(url, max_pages=1, max_depth=0)
        summary["results"].append(
            {
                "url": url,
                "title": title,
                **{k: result.get(k) for k in ("ok", "stored", "skipped", "dropped", "failed", "reasons")},
            }
        )
        if result.get("ok"):
            summary["ok"] += 1
        summary["stored"] += int(result.get("stored") or 0)
        summary["skipped"] += int(result.get("skipped") or 0)
        summary["dropped"] += int(result.get("dropped") or 0)
        summary["failed"] += int(result.get("failed") or 0)
        print(
            json.dumps(
                {
                    "title": title[:50],
                    "stored": result.get("stored"),
                    "dropped": result.get("dropped"),
                    "failed": result.get("failed"),
                    "reasons": (result.get("reasons") or [])[:2],
                },
                ensure_ascii=False,
            )
        )
    out = Path(__file__).resolve().parents[2] / "shared" / "sizheng_runs" / "theory_people_crawl.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: summary[k] for k in ("articles", "ok", "stored", "skipped", "dropped", "failed")}, ensure_ascii=False))
    return 0 if summary["stored"] or summary["skipped"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
