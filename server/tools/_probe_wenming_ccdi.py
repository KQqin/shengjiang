"""细化文明网理论栏与中纪委理论学习的链接形态。"""

from __future__ import annotations

import re
from urllib.parse import urljoin, urlparse

import httpx

UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Accept-Language": "zh-CN,zh;q=0.9",
}


def dump(name: str, url: str) -> None:
    client = httpx.Client(timeout=25, follow_redirects=True, headers=UA, verify=False)
    page = client.get(url)
    print("====", name, page.status_code, len(page.text), page.url)
    pairs = re.findall(r'<a[^>]+href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', page.text, re.I | re.S)
    host_counts: dict[str, int] = {}
    samples = []
    for href, raw in pairs:
        title = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", raw)).strip()
        absu = urljoin(str(page.url), href).split("#")[0]
        host = urlparse(absu).hostname or ""
        path = urlparse(absu).path or ""
        host_counts[host] = host_counts.get(host, 0) + 1
        if len(title) >= 8 and re.search(r"\.(html?|shtml)$", path, re.I):
            samples.append((title[:50], absu))
    print("hosts", sorted(host_counts.items(), key=lambda x: -x[1])[:8])
    for t, u in samples[:12]:
        print(" ", t, u)


def main() -> None:
    dump("ccdi_llxx", "https://www.ccdi.gov.cn/llxx/")
    dump("wenming", "http://www.wenming.cn/")
    for seed in [
        "http://www.wenming.cn/ll_pd/xjp/",
        "http://www.wenming.cn/djw/",
        "http://www.wenming.cn/special_pd/",
        "https://www.wenming.cn/djw/djw2016gz/",
        "http://www.wenming.cn/bwzx/",
    ]:
        try:
            dump("wm:" + seed, seed)
        except Exception as exc:
            print("FAIL", seed, type(exc).__name__, exc)
    dump("12371_xxzd", "https://www.12371.cn/special/xxzd/")
    # 社科网备用
    for seed in [
        "https://www.cssn.cn/",
        "http://www.cssn.cn/",
        "https://www.cssn.cn/zx/",
        "https://www.cssn.cn/skgz/",
    ]:
        try:
            dump("cssn:" + seed, seed)
        except Exception as exc:
            print("FAIL", seed, type(exc).__name__)


if __name__ == "__main__":
    main()
