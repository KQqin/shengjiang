"""看中纪委理论页正文抽取是否过短。"""

from __future__ import annotations

import re

import httpx

from agent.sizheng import MIN_CHARS, extract_html, http_fetch

URLS = [
    "https://www.ccdi.gov.cn/llxx/202612/t20261211_527075.html",  # dropped
    "https://www.ccdi.gov.cn/llxx/202612/t20261211_527078.html",  # stored
]


def main() -> None:
    print("MIN_CHARS", MIN_CHARS)
    for url in URLS:
        got = http_fetch(url)
        page = extract_html(got.text[:1_000_000], got.final_url)
        compact = "".join(page.text.split())
        print("====", url)
        print("status", got.status, "html", len(got.text), "title", page.title[:40], "chars", len(compact))
        print(page.text[:300].replace("\n", " | "))
        raw = got.text
        for pat in ("TRS_Editor", "Custom_UnionStyle", 'id="content"', "content_area", "detail_content", "News_text"):
            print(" ", pat, raw.find(pat))


if __name__ == "__main__":
    main()
