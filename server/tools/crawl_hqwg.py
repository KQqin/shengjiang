"""抓《红旗文稿》近几期正文进待检库。"""

from __future__ import annotations

import html
import json
import re
import sys
from pathlib import Path
from urllib.parse import urljoin, urlparse

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agent.web_agent import WebAgent

MULU = "https://www.qstheory.cn/hqwglist/mulu.htm"
YEAR_PAGES = [
    "http://www.qstheory.cn/dukan/hqwg/2024-01/16/c_1130060821.htm",
]
ART_RE = re.compile(r"/dukan/hqwg/20\d{2}-\d{2}/\d+/c_\d+\.htm")
UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Accept-Language": "zh-CN,zh;q=0.9",
}
SKIP_TITLE = ("目录", "网站声明", "本期重点推荐", "理论资源导航", "上一页", "下一页", "红旗文稿")
MAX_ARTICLES = 110
MAX_ISSUES = 12


def collect(client: httpx.Client) -> list[tuple[str, str]]:
    year_urls = list(YEAR_PAGES)
    try:
        mulu = client.get(MULU)
        if mulu.status_code < 400:
            for href in re.findall(r'href=["\']([^"\']+)["\']', mulu.text, re.I):
                absu = urljoin(str(mulu.url), href).split("#")[0]
                if re.search(r"/dukan/hqwg/20\d{2}-\d{2}/\d+/c_\d+\.htm", absu):
                    year_urls.append(absu)
    except Exception:
        pass
    year_urls = list(dict.fromkeys(year_urls))

    issues: list[tuple[str, str]] = []
    for year_url in year_urls:
        try:
            page = client.get(year_url)
        except Exception:
            continue
        if page.status_code >= 400:
            continue
        for href, raw in re.findall(r"<a[^>]+href=[\"']([^\"']+)[\"'][^>]*>(.*?)</a>", page.text, re.I | re.S):
            title = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", raw)).strip()
            absu = urljoin(str(page.url), html.unescape(href)).split("#")[0]
            if "红旗文稿" in title and "第" in title and "期" in title and ART_RE.search(urlparse(absu).path or ""):
                issues.append((title, absu))
    # 只取年份页里期号最大的若干期（优先 2024）
    def issue_key(item: tuple[str, str]) -> tuple[int, int]:
        title, url = item
        year = 0
        num = 0
        ym = re.search(r"(20\d{2})年第(\d+)期", title)
        if ym:
            year, num = int(ym.group(1)), int(ym.group(2))
        else:
            ym = re.search(r"/hqwg/(20\d{2})-", url)
            if ym:
                year = int(ym.group(1))
        return (year, num)

    uniq_issues = sorted(dict.fromkeys(issues), key=issue_key, reverse=True)[:MAX_ISSUES]

    found: dict[str, str] = {}
    for issue_title, issue_url in uniq_issues:
        try:
            page = client.get(issue_url)
        except Exception:
            continue
        if page.status_code >= 400:
            continue
        print("issue", issue_title, page.status_code)
        for href, raw in re.findall(r"<a[^>]+href=[\"']([^\"']+)[\"'][^>]*>(.*?)</a>", page.text, re.I | re.S):
            title = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", raw)).strip()
            absu = urljoin(str(page.url), html.unescape(href)).split("#")[0]
            if "qstheory.cn" not in (urlparse(absu).hostname or ""):
                continue
            if not ART_RE.search(urlparse(absu).path or ""):
                continue
            if any(mark in title for mark in SKIP_TITLE):
                continue
            if len(title) < 6:
                continue
            found[absu] = title
            if len(found) >= MAX_ARTICLES:
                break
        if len(found) >= MAX_ARTICLES:
            break
    return list(found.items())[:MAX_ARTICLES]


def main() -> int:
    client = httpx.Client(timeout=30, follow_redirects=True, headers=UA, verify=False)
    articles = collect(client)
    print(f"articles={len(articles)}")
    for url, title in articles[:6]:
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
    out = Path(__file__).resolve().parents[2] / "shared" / "sizheng_runs" / "hqwg2024_crawl.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: summary[k] for k in ("articles", "ok", "stored", "skipped", "dropped", "failed")}, ensure_ascii=False))
    return 0 if summary["stored"] or summary["skipped"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
