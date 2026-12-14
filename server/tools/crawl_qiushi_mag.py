"""从《求是》近几期目录页收集正文链接，逐篇抓进待检库。"""

from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path
from urllib.parse import urljoin

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agent.web_agent import WebAgent

ISSUES = [
    "https://www.qstheory.cn/20261129/32eab3e7b1b14ba6b7831e2cfe4cab09/c.html",  # 2026/23
    "https://www.qstheory.cn/20261114/c84763a0f73b459d915a6d253368cd77/c.html",  # 2026/22
    "https://www.qstheory.cn/20261102/f37b48f27cff402ea6cdec284fe7f90f/c.html",  # 2026/21
    "https://www.qstheory.cn/20261015/16ceeb9163ab4b45a87e7a0adb6d77f8/c.html",  # 2026/20
]
UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Accept-Language": "zh-CN,zh;q=0.9",
}
SKIP_TITLE = ("目录", "理论资源导航", "网站声明", "sitemap")


def collect_articles(client: httpx.Client) -> list[tuple[str, str]]:
    found: dict[str, str] = {}
    for issue in ISSUES:
        page = client.get(issue)
        page.raise_for_status()
        for href, raw in re.findall(r"<a[^>]+href=[\"']([^\"']+)[\"'][^>]*>(.*?)</a>", page.text, re.I | re.S):
            title = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", raw)).strip()
            url = urljoin(str(page.url), html.unescape(href))
            if not re.search(r"/20\d{6}/[0-9a-f]+/c\.html$", url):
                continue
            if any(mark in title for mark in SKIP_TITLE):
                continue
            if len(title) < 4:
                continue
            found[url] = title
    return sorted(found.items(), key=lambda item: item[0], reverse=True)


def main() -> int:
    client = httpx.Client(timeout=30, follow_redirects=True, headers=UA)
    articles = collect_articles(client)
    print(f"articles={len(articles)}")
    for title, url in ((t, u) for u, t in articles[:5]):
        print("sample", title[:60], url)
    agent = WebAgent()
    summary = {"articles": len(articles), "ok": 0, "stored": 0, "skipped": 0, "dropped": 0, "failed": 0, "results": []}
    for url, title in articles:
        result = agent.ingest(url, max_pages=1, max_depth=0)
        summary["results"].append({"url": url, "title": title, **{k: result.get(k) for k in ("ok", "stored", "skipped", "dropped", "failed", "reasons")}})
        if result.get("ok"):
            summary["ok"] += 1
        summary["stored"] += int(result.get("stored") or 0)
        summary["skipped"] += int(result.get("skipped") or 0)
        summary["dropped"] += int(result.get("dropped") or 0)
        summary["failed"] += int(result.get("failed") or 0)
        print(json.dumps({"title": title, "stored": result.get("stored"), "dropped": result.get("dropped"), "failed": result.get("failed"), "reasons": result.get("reasons")}, ensure_ascii=False))
    out = Path(__file__).resolve().parents[2] / "shared" / "sizheng_runs" / "qiushi_mag_crawl.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: summary[k] for k in ("articles", "ok", "stored", "skipped", "dropped", "failed")}, ensure_ascii=False))
    return 0 if summary["stored"] or summary["skipped"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
