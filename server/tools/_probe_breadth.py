"""低开销探测：新华理论、央视理论、党建杂志网。"""

from __future__ import annotations

import re
from urllib.parse import urljoin, urlparse

import httpx

UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Accept-Language": "zh-CN,zh;q=0.9",
}
SEEDS = [
    "http://www.news.cn/politics/xhll/index.htm",
    "https://www.news.cn/politics/xhll/index.htm",
    "http://www.xinhuanet.com/politics/xhll/",
    "https://www.xinhuanet.com/politics/xhll/",
    "http://www.xinhuanet.com/politics/",
    "https://theory.cctv.com/",
    "http://theory.cctv.com/",
    "https://tv.cctv.com/lm/llxq/",
    "http://www.dangjian.cn/",
    "https://www.dangjian.cn/",
    "http://dangjian.people.com.cn/",
    "https://dangjian.people.com.cn/",
    "http://www.djw.gov.cn/",
]


def main() -> None:
    client = httpx.Client(timeout=20, follow_redirects=True, headers=UA, verify=False, trust_env=False)
    for seed in SEEDS:
        try:
            page = client.get(seed)
        except Exception as exc:
            print("FAIL", seed, type(exc).__name__)
            continue
        title = re.sub(
            r"\s+",
            " ",
            (re.findall(r"<title[^>]*>(.*?)</title>", page.text, re.I | re.S) or [""])[0],
        )[:70]
        arts = []
        for href, raw in re.findall(r'<a[^>]+href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', page.text, re.I | re.S):
            t = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", raw)).strip()
            absu = urljoin(str(page.url), href).split("#")[0]
            path = urlparse(absu).path or ""
            if len(t) < 8:
                continue
            if not re.search(r"\.(html?|shtml|htm)$", path, re.I):
                continue
            if any(x in path.lower() for x in ("index", "list", "channel")):
                continue
            arts.append((t[:40], absu))
        print(page.status_code, len(page.text), "arts", len(arts), seed, "->", str(page.url)[:75])
        print(" ", title)
        for t, u in arts[:6]:
            print("  ", t, u)


if __name__ == "__main__":
    main()
