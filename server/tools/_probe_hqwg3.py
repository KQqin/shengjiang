"""从红旗文稿年份页挖出期次与正文链接。"""

from __future__ import annotations

import re
from urllib.parse import urljoin, urlparse

import httpx

UA = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Accept-Language": "zh-CN,zh;q=0.9",
}
YEAR = "http://www.qstheory.cn/dukan/hqwg/2024-01/16/c_1130060821.htm"
ART_RE = re.compile(r"/20\d{2}-\d{2}/\d+/c_\d+\.htm")


def main() -> None:
    client = httpx.Client(timeout=25, follow_redirects=True, headers=UA, verify=False)
    year = client.get(YEAR)
    print("YEAR", year.status_code, len(year.text))
    issues = []
    for href, raw in re.findall(r'<a[^>]+href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', year.text, re.I | re.S):
        title = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", raw)).strip()
        absu = urljoin(str(year.url), href).split("#")[0]
        if "红旗文稿" in title and "第" in title and "期" in title:
            issues.append((title, absu))
        elif re.search(r"hqwg/20\d{2}", absu) and absu != YEAR:
            issues.append((title or absu, absu))
    uniq_issues = list(dict.fromkeys(issues))
    print("issues", len(uniq_issues))
    for title, url in uniq_issues[:15]:
        print(" ", title[:40], url)

    articles: dict[str, str] = {}
    for title, url in uniq_issues[:8]:
        page = client.get(url)
        print("ISSUE", title[:30], page.status_code, len(page.text), page.url)
        for href, raw in re.findall(r'<a[^>]+href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', page.text, re.I | re.S):
            t = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", raw)).strip()
            absu = urljoin(str(page.url), href).split("#")[0]
            path = urlparse(absu).path or ""
            if not ART_RE.search(path):
                continue
            if "qstheory.cn" not in (urlparse(absu).hostname or ""):
                continue
            if any(x in t for x in ("目录", "上一页", "下一页", "红旗文稿", "首页")):
                continue
            if len(t) < 6:
                continue
            articles[absu] = t
            print("   ART", t[:50], absu)

    print("total arts", len(articles))
    if not articles:
        return
    sample_url, sample_title = next(iter(articles.items()))
    page = client.get(sample_url)
    print("SAMPLE", sample_title, page.status_code, len(page.text))
    plain = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", page.text))
    print(plain[300:1400][:700])


if __name__ == "__main__":
    main()
