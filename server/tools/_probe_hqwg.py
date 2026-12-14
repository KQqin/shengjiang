"""探测红旗文稿 / 求是理论栏目结构。"""

from __future__ import annotations

import re
from urllib.parse import urljoin, urlparse

import httpx

UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Accept-Language": "zh-CN,zh;q=0.9",
}
SEEDS = [
    "http://www.qstheory.cn/",
    "https://www.qstheory.cn/",
    "http://www.qstheory.cn/qshyjx/index.htm",
    "http://www.qstheory.cn/dukan/hqwg/index.htm",
    "https://www.qstheory.cn/dukan/hqwg/index.htm",
    "http://www.qstheory.cn/laigao/index.htm",
]


def main() -> None:
    client = httpx.Client(timeout=25, follow_redirects=True, headers=UA, verify=False)
    for seed in SEEDS:
        try:
            page = client.get(seed)
        except Exception as exc:
            print("FAIL", seed, type(exc).__name__, exc)
            continue
        print(seed, page.status_code, len(page.text), str(page.url)[:80])
        hrefs = re.findall(r'href=["\']([^"\']+)["\']', page.text, re.I)
        arts = []
        for href in hrefs:
            absu = urljoin(str(page.url), href)
            path = urlparse(absu).path or ""
            if re.search(r"/20\d{2}-\d{2}/\d+/c_\d+\.htm", path) or re.search(
                r"/n\d+/20\d{2}/", path
            ):
                arts.append(absu)
            if "hqwg" in path or "hongqi" in path.lower() or "红旗" in href:
                arts.append(absu)
        print("  links", len(hrefs), "articleish", len(set(arts)))
        for u in list(dict.fromkeys(arts))[:8]:
            print("  ", u)
        titles = re.findall(r"<title[^>]*>(.*?)</title>", page.text, re.I | re.S)
        if titles:
            print("  title", re.sub(r"\s+", " ", titles[0])[:80])


if __name__ == "__main__":
    main()
