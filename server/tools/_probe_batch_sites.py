"""一次探测多个待抓站点：状态码、正文链接样例。"""

from __future__ import annotations

import re
from urllib.parse import urljoin, urlparse

import httpx

UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Accept-Language": "zh-CN,zh;q=0.9",
}
SITES = {
    "sizheng": [
        "http://www.chinaism.cn/",
        "https://www.chinaism.cn/",
        "http://www.wenming.cn/",
        "https://www.wenming.cn/ll_pd/",
        "http://www.xuexi.cn/",
    ],
    "cssn_marx": [
        "http://marxism.cssn.cn/",
        "https://marxism.cssn.cn/",
        "http://www.cssn.cn/zx/bwyc/",
        "https://www.cssn.cn/zx/bwyc/",
        "http://www.cssn.cn/marxism/",
    ],
    "ccdi_theory": [
        "https://www.ccdi.gov.cn/llxx/",
        "http://www.ccdi.gov.cn/llxx/",
        "https://www.ccdi.gov.cn/yaowenn/index.html",
        "https://www.ccdi.gov.cn/toutiaon/index.html",
    ],
    "siyan": [
        "http://www.siyanhui.com/",
        "https://www.siyanhui.com/",
        "http://www.71.cn/",
    ],
    "zgjx": [
        "http://www.jcw.gov.cn/",
        "https://www.12371.cn/special/xxzd/",
    ],
}


def articleish(url: str) -> bool:
    path = urlparse(url).path or ""
    return bool(
        re.search(r"/t20\d{6}_\d+\.html?", path)
        or re.search(r"/n\d+/20\d{2}/", path)
        or re.search(r"/20\d{2}-\d{2}/\d+/c_\d+", path)
        or re.search(r"/content_\d+\.html?", path)
        or re.search(r"/\d{4}/\d{2}/\d{2}/", path)
        or re.search(r"/c\d+-\d+\.html?", path)
    )


def main() -> None:
    client = httpx.Client(timeout=20, follow_redirects=True, headers=UA, verify=False)
    for name, seeds in SITES.items():
        print("====", name)
        for seed in seeds:
            try:
                page = client.get(seed)
            except Exception as exc:
                print(" FAIL", seed, type(exc).__name__)
                continue
            hrefs = re.findall(r'href=["\']([^"\']+)["\']', page.text, re.I)
            arts = []
            for href in hrefs:
                absu = urljoin(str(page.url), href).split("#")[0]
                if articleish(absu):
                    arts.append(absu)
            title = re.sub(
                r"\s+",
                " ",
                (re.findall(r"<title[^>]*>(.*?)</title>", page.text, re.I | re.S) or [""])[0],
            )[:60]
            print(page.status_code, len(page.text), "arts", len(set(arts)), seed, "->", str(page.url)[:70])
            print(" ", title)
            for u in list(dict.fromkeys(arts))[:5]:
                print("  ", u)


if __name__ == "__main__":
    main()
