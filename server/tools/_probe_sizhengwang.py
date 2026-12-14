"""探测高校思政网是否有可抓列表。"""

from __future__ import annotations

import re
from urllib.parse import urljoin

import httpx

UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Accept-Language": "zh-CN,zh;q=0.9",
}


def main() -> None:
    client = httpx.Client(timeout=25, follow_redirects=True, headers=UA, verify=False)
    home = client.get("https://www.sizhengwang.cn/")
    print("home", home.status_code, len(home.text))
    print(home.text[:1500])
    print("---links---")
    for href in re.findall(r'href=["\']([^"\']+)["\']', home.text, re.I)[:40]:
        print(urljoin(str(home.url), href))
    for path in [
        "/article/index",
        "/api/article/list",
        "/news/",
        "/theory/",
        "/szzx/",
        "/llxx/",
        "/gzdt/",
    ]:
        url = "https://www.sizhengwang.cn" + path
        try:
            page = client.get(url)
            print(path, page.status_code, len(page.text), str(page.url)[:80])
        except Exception as exc:
            print(path, type(exc).__name__)


if __name__ == "__main__":
    main()
