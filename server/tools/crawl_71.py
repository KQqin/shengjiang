"""抓宣讲家网近期正文进待检库。统一走 http。"""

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
    "http://www.71.cn/",
    "http://www.71.cn/sddjt/",
]
SITEMAP = "http://www.71.cn/xml/sitemap.xml"
ARTICLE_RE = re.compile(r"/(20\d{2})/(\d{4})/(\d+)\.s?html?$", re.I)
SKIP_TITLE = ("课件", "短视频", "图解", "纪录片", "更多", "V视角", "系列纪录片")
UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Accept-Language": "zh-CN,zh;q=0.9",
}
MAX_ARTICLES = 110


def clean_url(url: str) -> str:
    parts = urlparse(url.strip())
    host = (parts.hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]
    if host == "71.cn":
        host = "www.71.cn"
    path = parts.path or "/"
    return urlunparse(("http", host, path, "", "", ""))


def collect(client: httpx.Client) -> list[tuple[str, str]]:
    found: dict[str, str] = {}
    for seed in SEEDS:
        try:
            page = client.get(seed)
        except Exception:
            continue
        if page.status_code >= 400:
            continue
        for href, raw in re.findall(r"<a[^>]+href=[\"']([^\"']+)[\"'][^>]*>(.*?)</a>", page.text, re.I | re.S):
            title = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", raw)).strip()
            absu = clean_url(urljoin(str(page.url), html.unescape(href)))
            if "71.cn" not in (urlparse(absu).hostname or ""):
                continue
            if "special.71.cn" in absu:
                continue
            if not ARTICLE_RE.search(urlparse(absu).path or ""):
                continue
            if any(mark in title for mark in SKIP_TITLE):
                continue
            if len(title) < 8:
                continue
            found[absu] = title
    # sitemap 补近期文章
    try:
        sm = client.get(SITEMAP)
        if sm.status_code < 400:
            for loc in re.findall(r"<loc>(.*?)</loc>", sm.text, re.I):
                absu = clean_url(loc)
                m = ARTICLE_RE.search(urlparse(absu).path or "")
                if not m:
                    continue
                if m.group(1) < "2026":
                    continue
                found.setdefault(absu, absu)
    except Exception:
        pass

    def key(item: tuple[str, str]) -> tuple[str, str, str]:
        m = ARTICLE_RE.search(urlparse(item[0]).path or "")
        if not m:
            return ("0000", "0000", "0")
        return (m.group(1), m.group(2), m.group(3))

    ranked = sorted(found.items(), key=key, reverse=True)
    return ranked[:MAX_ARTICLES]


def main() -> int:
    client = httpx.Client(timeout=40, follow_redirects=True, headers=UA)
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
                    "title": (title if not title.startswith("http") else title[-40:])[:50],
                    "stored": result.get("stored"),
                    "dropped": result.get("dropped"),
                    "failed": result.get("failed"),
                    "reasons": (result.get("reasons") or [])[:2],
                },
                ensure_ascii=False,
            )
        )
    out = Path(__file__).resolve().parents[2] / "shared" / "sizheng_runs" / "71_crawl.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: summary[k] for k in ("articles", "ok", "stored", "skipped", "dropped", "failed")}, ensure_ascii=False))
    return 0 if summary["stored"] or summary["skipped"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
