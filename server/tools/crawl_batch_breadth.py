"""广度浅抓：新华理论、人民网党建、央视理论首页可收链。"""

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

UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Accept-Language": "zh-CN,zh;q=0.9",
}
MAX = 90
SKIP = ("更多", "首页", "下一页", "上一页", "征稿", "版权", "图解", "视频", "短视频", "漫谈斯理")


def clean(url: str) -> str:
    parts = urlparse(url.strip())
    host = (parts.hostname or "").lower()
    path = parts.path or "/"
    if path != "/" and path.endswith("/"):
        path = path[:-1]
    return f"{parts.scheme or 'http'}://{host}{path}"


def harvest(client: httpx.Client, seeds: list[str], host_ok, path_re: re.Pattern[str]) -> list[tuple[str, str]]:
    found: dict[str, str] = {}
    for seed in seeds:
        try:
            page = client.get(seed)
        except Exception:
            continue
        if page.status_code >= 400:
            continue
        for href, raw in re.findall(r"<a[^>]+href=[\"']([^\"']+)[\"'][^>]*>(.*?)</a>", page.text, re.I | re.S):
            title = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", raw)).strip()
            absu = clean(urljoin(str(page.url), html.unescape(href)))
            host = urlparse(absu).hostname or ""
            path = urlparse(absu).path or ""
            if not host_ok(host):
                continue
            if not path_re.search(path):
                continue
            if any(mark in title for mark in SKIP):
                continue
            if len(title) < 8:
                continue
            found[absu] = title
            if len(found) >= MAX:
                return list(found.items())
    return list(found.items())


SITES = {
    "xinhua_xhll": {
        "seeds": [
            "http://www.xinhuanet.com/politics/xhll/",
            "https://www.news.cn/politics/xhll/",
            "http://www.xinhuanet.com/politics/xhll/lldt/index.html",
            "http://www.xinhuanet.com/politics/xhll/mtsl/index.html",
            "http://www.news.cn/comments/",
            "https://www.news.cn/comments/",
        ],
        "host_ok": lambda h: "xinhuanet.com" in h or "news.cn" in h,
        "path_re": re.compile(r"/(politics|comments)/20\d{6}/[0-9a-f]+/c\.html$", re.I),
    },
    "people_dangjian": {
        "seeds": [
            "http://dangjian.people.com.cn/",
            "https://dangjian.people.com.cn/",
        ],
        "host_ok": lambda h: "dangjian.people.com.cn" in h or "cpc.people.com.cn" in h,
        "path_re": re.compile(r"/n1/20\d{2}/\d{4}/c\d+-\d+\.html?$", re.I),
    },
    "cctv_theory": {
        "seeds": ["https://theory.cctv.com/", "http://theory.cctv.com/"],
        "host_ok": lambda h: "cctv.com" in h,
        "path_re": re.compile(r"/ARTI[\w]+\.shtml$", re.I),
    },
}


def run_site(name: str, conf: dict, agent: WebAgent, client: httpx.Client) -> dict:
    articles = harvest(client, conf["seeds"], conf["host_ok"], conf["path_re"])
    print(f"[{name}] articles={len(articles)}")
    for url, title in articles[:4]:
        print(" sample", title[:48], url)
    summary = {
        "site": name,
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
        for key in ("stored", "skipped", "dropped", "failed"):
            summary[key] += int(result.get(key) or 0)
        print(
            json.dumps(
                {
                    "site": name,
                    "title": title[:40],
                    "stored": result.get("stored"),
                    "dropped": result.get("dropped"),
                    "skipped": result.get("skipped"),
                    "failed": result.get("failed"),
                },
                ensure_ascii=False,
            )
        )
    out = Path(__file__).resolve().parents[2] / "shared" / "sizheng_runs" / f"{name}_crawl.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: summary[k] for k in ("site", "articles", "ok", "stored", "skipped", "dropped", "failed")}, ensure_ascii=False))
    return summary


def main() -> int:
    client = httpx.Client(timeout=30, follow_redirects=True, headers=UA, verify=False, trust_env=False)
    agent = WebAgent()
    totals = []
    for name, conf in SITES.items():
        totals.append(run_site(name, conf, agent, client))
    print(
        "TOTAL",
        json.dumps(
            {
                "sites": len(totals),
                "articles": sum(x["articles"] for x in totals),
                "stored": sum(x["stored"] for x in totals),
                "dropped": sum(x["dropped"] for x in totals),
            },
            ensure_ascii=False,
        ),
    )
    return 0 if any(x["stored"] for x in totals) else 1


if __name__ == "__main__":
    raise SystemExit(main())
