"""深入探测红旗文稿目录与正文。"""

from __future__ import annotations

import re
from urllib.parse import urljoin, urlparse

import httpx

UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Accept-Language": "zh-CN,zh;q=0.9",
}


def main() -> None:
    client = httpx.Client(timeout=25, follow_redirects=True, headers=UA, verify=False)
    toc = client.get("https://www.qstheory.cn/hqwglist/mulu.htm")
    print("TOC", toc.status_code, len(toc.text), toc.url)
    hrefs = re.findall(r'href=["\']([^"\']+)["\']', toc.text, re.I)
    arts: list[str] = []
    for href in hrefs:
        absu = urljoin(str(toc.url), href)
        host = urlparse(absu).hostname or ""
        path = urlparse(absu).path or ""
        if "qstheory.cn" not in host:
            continue
        if re.search(r"/20\d{2}-\d{2}/\d+/c_\d+\.htm", path) or "hqwg" in path or "dukan" in path:
            arts.append(absu.split("#")[0])
    uniq = list(dict.fromkeys(arts))
    print("arts", len(uniq))
    for url in uniq[:25]:
        print(" ", url)

    sample = None
    for url in uniq:
        if re.search(r"c_\d+\.htm", url) and "mulu" not in url:
            sample = url
            break
    if not sample and uniq:
        # 打开一期目录再找正文
        issue = uniq[0]
        page = client.get(issue)
        print("ISSUE", issue, page.status_code, len(page.text))
        for href in re.findall(r'href=["\']([^"\']+)["\']', page.text, re.I):
            absu = urljoin(str(page.url), href).split("#")[0]
            if re.search(r"/20\d{2}-\d{2}/\d+/c_\d+\.htm", urlparse(absu).path or ""):
                sample = absu
                print("  art", absu)
                if sample:
                    break

    if not sample:
        print("no sample")
        return
    page = client.get(sample)
    print("SAMPLE", sample, page.status_code, len(page.text))
    title = re.sub(
        r"\s+",
        " ",
        (re.findall(r"<title[^>]*>(.*?)</title>", page.text, re.I | re.S) or [""])[0],
    )
    print("title", title[:120])
    plain = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", page.text))
    print("plain", plain[400:1100][:500])


if __name__ == "__main__":
    main()
