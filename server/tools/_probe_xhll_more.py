"""从新华理论首页挖更多栏目与分页。"""

from __future__ import annotations

import re
from urllib.parse import urljoin, urlparse

import httpx

UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Accept-Language": "zh-CN,zh;q=0.9",
}


def main() -> None:
    client = httpx.Client(timeout=20, follow_redirects=True, headers=UA, verify=False, trust_env=False)
    page = client.get("http://www.xinhuanet.com/politics/xhll/")
    hrefs = sorted(set(urljoin(str(page.url), h) for h in re.findall(r'href=["\']([^"\']+)["\']', page.text, re.I)))
    for u in hrefs:
        host = urlparse(u).hostname or ""
        path = urlparse(u).path or ""
        if "xinhuanet" not in host and "news.cn" not in host:
            continue
        if any(k in path for k in ("xhll", "theory", "ll", "comments", "xjp", "xxjxs")):
            print("nav", u)
    # 试 comments 理论评论
    for seed in [
        "http://www.news.cn/politics/xhll/dsj.htm",
        "http://www.xinhuanet.com/politics/xhll/dsj.htm",
        "http://www.news.cn/comments/",
        "https://www.news.cn/politics/leaders/",
        "http://www.xinhuanet.com/politics/xxjxs/",
        "https://www.news.cn/politics/xxjxs/",
    ]:
        try:
            p = client.get(seed)
        except Exception as exc:
            print("FAIL", seed, type(exc).__name__)
            continue
        arts = re.findall(r'href=["\']([^"\']+/20\d{6}/[0-9a-f]+/c\.html)["\']', p.text, re.I)
        arts2 = re.findall(r'href=["\']([^"\']+/c_\d+\.htm)["\']', p.text, re.I)
        print(seed, p.status_code, len(p.text), "new", len(set(arts)), "old", len(set(arts2)))
        for a in list(dict.fromkeys(arts))[:4]:
            print(" ", urljoin(str(p.url), a))


if __name__ == "__main__":
    main()
