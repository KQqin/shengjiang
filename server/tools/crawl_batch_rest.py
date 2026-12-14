"""低开销连抓：中纪委理论学习、文明网思政、共产党员网学“习”。"""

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
MAX_PER_SITE = 100
SKIP = ("更多", "首页", "下一页", "上一页", "版权", "网站地图", "理论资源导航")


def clean(url: str) -> str:
    parts = urlparse(url.strip())
    host = (parts.hostname or "").lower()
    path = parts.path or "/"
    if path != "/" and path.endswith("/"):
        path = path[:-1]
    scheme = parts.scheme or "https"
    return f"{scheme}://{host}{path}"


def harvest(
    client: httpx.Client,
    seeds: list[str],
    host_ok,
    path_re: re.Pattern[str],
    title_skip: re.Pattern[str] | None = None,
) -> list[tuple[str, str]]:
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
            if title_skip and title_skip.search(title):
                continue
            if len(title) < 8:
                continue
            found[absu] = title
            if len(found) >= MAX_PER_SITE:
                break
        if len(found) >= MAX_PER_SITE:
            break
    return list(found.items())


SITES = {
    "ccdi_llxx": {
        "seeds": [
            "https://www.ccdi.gov.cn/llxx/",
            "https://www.ccdi.gov.cn/llxx/index_1.html",
            "https://www.ccdi.gov.cn/llxx/index_2.html",
            "https://www.ccdi.gov.cn/llxx/index_3.html",
            "https://www.ccdi.gov.cn/llxx/index_4.html",
            "https://www.ccdi.gov.cn/llxx/index_5.html",
            "https://www.ccdi.gov.cn/llxx/index_6.html",
            "https://www.ccdi.gov.cn/llxx/index_7.html",
            "https://www.ccdi.gov.cn/llxx/index_8.html",
            "https://www.ccdi.gov.cn/llxx/index_9.html",
        ],
        "host_ok": lambda h: "ccdi.gov.cn" in h,
        "path_re": re.compile(r"/llxx/\d{6}/t\d+_\d+\.html?$", re.I),
    },
    "wenming_zyh": {
        "seeds": [
            "http://www.wenming.cn/zyh/index.html",
            "http://www.wenming.cn/zyh/tsyj.html",
            "http://www.wenming.cn/zyh/gzyj.html",
            "http://www.wenming.cn/zyh/jcjy.html",
        ],
        "host_ok": lambda h: "wenming.cn" in h,
        "path_re": re.compile(r"/20\d{6}/[0-9a-f]+/c\.html$", re.I),
        "title_skip": re.compile(r"第\d+期$"),
    },
    "cpc_xxzd": {
        "seeds": ["https://www.12371.cn/special/xxzd/"],
        "host_ok": lambda h: "12371.cn" in h,
        "path_re": re.compile(r"/20\d{2}/\d{2}/\d{2}/ARTI\d+\.shtml$", re.I),
    },
}


def run_site(name: str, conf: dict, agent: WebAgent, client: httpx.Client) -> dict:
    articles = harvest(
        client,
        conf["seeds"],
        conf["host_ok"],
        conf["path_re"],
        conf.get("title_skip"),
    )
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
        if result.get("stored") or result.get("dropped") or result.get("failed"):
            print(
                json.dumps(
                    {
                        "site": name,
                        "title": title[:40],
                        "stored": result.get("stored"),
                        "dropped": result.get("dropped"),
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
