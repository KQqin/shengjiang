"""抓旗帜网理论与党建栏目正文进待检库。"""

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
    "http://www.qizhiwang.org.cn/",
    "http://www.qizhiwang.org.cn/GB/422355/index.html",  # 理论武装
    "http://www.qizhiwang.org.cn/GB/432994/index.html",  # 政治建设
    "http://www.qizhiwang.org.cn/GB/457278/index.html",  # 基层组织
    "http://www.qizhiwang.org.cn/GB/457277/index.html",  # 正风肃纪
    "http://www.qizhiwang.org.cn/GB/422353/422369/index.html",  # 工委工作
]
ARTICLE_RE = re.compile(r"/n1/(20\d{2})/(\d{4})/c(\d+)-(\d+)\.html?$", re.I)
SKIP_TITLE = ("更多", "首页", "下一页", "上一页", "工委简介", "通知公告")
UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Accept-Language": "zh-CN,zh;q=0.9",
}
MAX_ARTICLES = 110
# 优先理论武装、政治建设、正风肃纪、基层组织、重要新闻
PRIORITY_CH = ("422355", "432994", "457277", "457278", "422351", "422369")


def clean_url(url: str) -> str:
    parts = urlparse(url.strip())
    host = (parts.hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]
    if host == "qizhiwang.org.cn":
        host = "www.qizhiwang.org.cn"
    path = parts.path or "/"
    return urlunparse(("http", host, path, "", "", ""))


def rank(url: str) -> tuple[int, int, int]:
    m = ARTICLE_RE.search(urlparse(url).path or "")
    if not m:
        return (99, 0, 0)
    year, md, ch, nid = m.group(1), m.group(2), m.group(3), m.group(4)
    pri = 99
    for index, code in enumerate(PRIORITY_CH):
        if ch == code:
            pri = index
            break
    return (pri, -int(year + md), -int(nid))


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
            if "qizhiwang.org.cn" not in (urlparse(absu).hostname or ""):
                continue
            if not ARTICLE_RE.search(urlparse(absu).path or ""):
                continue
            if any(mark in title for mark in SKIP_TITLE):
                continue
            if len(title) < 6:
                continue
            found[absu] = title
    ranked = sorted(found.items(), key=lambda item: rank(item[0]))
    return ranked[:MAX_ARTICLES]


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
    out = Path(__file__).resolve().parents[2] / "shared" / "sizheng_runs" / "qizhi_crawl.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: summary[k] for k in ("articles", "ok", "stored", "skipped", "dropped", "failed")}, ensure_ascii=False))
    return 0 if summary["stored"] or summary["skipped"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
