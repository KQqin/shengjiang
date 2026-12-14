"""探测中纪委理论、高校思政网、文明网思政栏。"""

from __future__ import annotations

import re
from urllib.parse import urljoin, urlparse

import httpx

UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Accept-Language": "zh-CN,zh;q=0.9",
}
SEEDS = [
    "https://www.ccdi.gov.cn/llxx/",
    "https://www.sizhengwang.cn/",
    "http://www.sizhengwang.cn/",
    "http://www.wenming.cn/zyh/index.html",
    "http://siyanhui.wenming.cn/",
    "https://www.12371.cn/special/xxzd/",
]


def main() -> None:
    client = httpx.Client(timeout=25, follow_redirects=True, headers=UA, verify=False)
    for seed in SEEDS:
        try:
            page = client.get(seed)
        except Exception as exc:
            print("FAIL", seed, type(exc).__name__)
            continue
        print("====", seed, page.status_code, len(page.text), str(page.url)[:80])
        pairs = re.findall(r'<a[^>]+href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', page.text, re.I | re.S)
        arts = []
        for href, raw in pairs:
            title = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", raw)).strip()
            absu = urljoin(str(page.url), href).split("#")[0]
            path = urlparse(absu).path or ""
            host = (urlparse(absu).hostname or "").lower()
            if len(title) < 8:
                continue
            if not re.search(r"\.(html?|shtml)$", path, re.I):
                continue
            if any(x in path for x in ("/index", "/list", "bqsm")):
                continue
            arts.append((title[:48], absu, host))
        print("arts", len(arts))
        for t, u, h in arts[:10]:
            print(" ", t, u)
        # 抽样正文
        for t, u, h in arts[:3]:
            try:
                sample = client.get(u)
            except Exception:
                continue
            plain = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", sample.text))
            print(" SAMPLE", sample.status_code, len(sample.text), t)
            print(" ", plain[200:700][:280])


if __name__ == "__main__":
    main()
