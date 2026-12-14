import re
from collections import Counter
from urllib.parse import urljoin, urlparse

import httpx

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
    "Accept-Language": "zh-CN,zh;q=0.9",
}
client = httpx.Client(timeout=30, follow_redirects=True, headers=headers, verify=False)
ARTICLE_RE = re.compile(r"/n1/20\d{2}/\d{4}/c\d+-\d+\.html?$", re.I)
seeds = [
    "http://www.qizhiwang.org.cn/",
    "http://www.qizhiwang.org.cn/GB/422355/index.html",  # 理论武装
    "http://www.qizhiwang.org.cn/GB/432994/index.html",  # 政治建设
    "http://www.qizhiwang.org.cn/GB/457278/index.html",  # 基层组织
    "http://www.qizhiwang.org.cn/GB/457277/index.html",  # 正风肃纪
    "http://www.qizhiwang.org.cn/GB/422353/422369/index.html",  # 工委工作
]
found = {}
tops = Counter()
for seed in seeds:
    try:
        r = client.get(seed)
    except Exception as exc:
        print("ERR", seed, exc)
        continue
    print(seed, r.status_code, len(r.text))
    for href, raw in re.findall(r"<a[^>]+href=[\"']([^\"']+)[\"'][^>]*>(.*?)</a>", r.text, re.I | re.S):
        title = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", raw)).strip()
        absu = urljoin(str(r.url), href)
        if "qizhiwang.org.cn" not in (urlparse(absu).hostname or ""):
            continue
        path = urlparse(absu).path or ""
        if not ARTICLE_RE.search(path):
            continue
        if len(title) < 6:
            continue
        found[absu.split("#")[0]] = title
        # channel id in path like c422355
        m = re.search(r"/(c\d+)-", path)
        tops[m.group(1) if m else "other"] += 1
print("articles", len(found))
print("channels", tops.most_common(15))
for url, title in list(sorted(found.items(), reverse=True))[:12]:
    print(title[:70], "|", url)

sample = "http://www.qizhiwang.org.cn/n1/2026/1207/c422369-40846736.html"
r = client.get(sample)
print("SAMPLE", r.status_code, len(r.text))
title = re.search(r"<title>(.*?)</title>", r.text, re.I | re.S)
print("title", re.sub(r"\s+", " ", title.group(1)).strip() if title else "")
for mark in ["来源", "作者", "责编", "完善党的", "登录", "发表"]:
    print(mark, r.text.find(mark))
body = re.sub(r"<script[\s\S]*?</script>|<style[\s\S]*?</style>", " ", r.text, flags=re.I)
txt = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", body)).strip()
print(txt[:900])
print("---TAIL---")
print(txt[-300:])
