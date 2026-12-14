"""补探新华理论分页、央视理论栏目、党建网理论栏。"""

from __future__ import annotations

import re
from urllib.parse import urljoin, urlparse

import httpx

UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Accept-Language": "zh-CN,zh;q=0.9",
}
SEEDS = [
    "http://www.xinhuanet.com/politics/xhll/",
    "https://www.news.cn/politics/xhll/",
    "http://www.xinhuanet.com/politics/xhll/index.html",
    "https://theory.cctv.com/llqy/",
    "https://theory.cctv.com/gcyl/",
    "https://theory.cctv.com/dsj/",
    "https://theory.cctv.com/special/",
    "http://www.dangjian.cn/ll/",
    "http://www.dangjian.cn/djll/",
    "http://www.dangjian.cn/llxx/",
    "http://www.dangjian.cn/sz/",
    "http://www.dangjian.cn/tt/",
    "http://dangjian.people.com.cn/GB/136058/index.html",
    "http://dangjian.people.com.cn/GB/394291/index.html",
]


def main() -> None:
    client = httpx.Client(timeout=20, follow_redirects=True, headers=UA, verify=False, trust_env=False)
    for seed in SEEDS:
        try:
            page = client.get(seed)
        except Exception as exc:
            print("FAIL", seed, type(exc).__name__)
            continue
        arts = []
        for href, raw in re.findall(r'<a[^>]+href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', page.text, re.I | re.S):
            t = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", raw)).strip()
            absu = urljoin(str(page.url), href).split("#")[0]
            path = urlparse(absu).path or ""
            if len(t) < 8 or not re.search(r"\.(html?|shtml|htm)$", path, re.I):
                continue
            arts.append((t[:42], absu))
        print(page.status_code, len(page.text), "arts", len(arts), seed)
        for t, u in arts[:5]:
            print(" ", t, u)


if __name__ == "__main__":
    main()
