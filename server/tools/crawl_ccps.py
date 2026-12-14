"""抓中央党校（国家行政学院）网学习思想库等正文进待检库。"""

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
    "https://www.ccps.gov.cn/xxsxk/",
    "https://www.ccps.gov.cn/xxsxk/zyls/",
    "https://www.ccps.gov.cn/xxsxk/xzx/",
    "https://www.ccps.gov.cn/xxsxk/xldxgz/",
    "https://www.ccps.gov.cn/xtt/",
    "https://www.ccps.gov.cn/xwpd/rdxw/",
    "https://www.ccps.gov.cn/xwpd/jyky/",
    "https://www.ccps.gov.cn/xwpd/jgdj/",
]
ARTICLE_RE = re.compile(r"/t(\d{8})_\d+\.s?html?$", re.I)
UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Accept-Language": "zh-CN,zh;q=0.9",
}
SKIP_TITLE = ("邮箱", "网站地图", "纠错", "更多", "下一页", "上一页")
MAX_ARTICLES = 110
# 优先重要论述与学习栏目
PRIORITY = ("/xxsxk/zyls/", "/xxsxk/xldxgz/", "/xxsxk/xzx/", "/xxsxk/")


def clean_url(url: str) -> str:
    parts = urlparse(url.strip())
    host = (parts.hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]
    if host == "ccps.gov.cn":
        host = "www.ccps.gov.cn"
    path = parts.path or "/"
    return urlunparse(("https", host, path, "", "", ""))


def score(url: str) -> tuple[int, str]:
    path = urlparse(url).path or ""
    m = ARTICLE_RE.search(path)
    date = m.group(1) if m else "00000000"
    pri = 9
    for index, prefix in enumerate(PRIORITY):
        if prefix in path:
            pri = index
            break
    return pri, date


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
            if title.startswith("var content"):
                title = ""
            absu = clean_url(urljoin(str(page.url), html.unescape(href)))
            if "ccps.gov.cn" not in (urlparse(absu).hostname or ""):
                continue
            if not ARTICLE_RE.search(urlparse(absu).path or ""):
                continue
            if any(mark in title for mark in SKIP_TITLE):
                continue
            if not title or len(title) < 6:
                title = found.get(absu) or absu
            found[absu] = title if len(title) >= 6 else found.get(absu, absu)
    ranked = sorted(found.items(), key=lambda item: score(item[0]))
    # score returns (pri, date) — want pri asc, date desc
    ranked.sort(key=lambda item: (score(item[0])[0], -int(score(item[0])[1])))
    return ranked[:MAX_ARTICLES]


def main() -> int:
    client = httpx.Client(timeout=40, follow_redirects=True, headers=UA, verify=False)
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
    out = Path(__file__).resolve().parents[2] / "shared" / "sizheng_runs" / "ccps_crawl.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: summary[k] for k in ("articles", "ok", "stored", "skipped", "dropped", "failed")}, ensure_ascii=False))
    return 0 if summary["stored"] or summary["skipped"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
