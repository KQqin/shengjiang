"""网页智能体。只抓公开站点、写入思政库、按问题读库。不生成课件。"""

from __future__ import annotations

import re

from agent.sizheng import crawl_site, format_sizheng, http_fetch, run_crawl, search_hits
from agent.sizheng_store import qdrant_status

_URL = re.compile(r"https?://[^\s<>]+")


class WebAgent:
    name = "web"

    def __init__(self, store=None, embedder=None, fetch=None) -> None:
        self.store = store
        self.embedder = embedder
        self.fetch = fetch

    def status(self) -> dict:
        return {"agent": self.name, "status": "ok", "qdrant": qdrant_status()}

    def ingest(self, url: str, *, max_pages: int = 40, max_depth: int = 2) -> dict:
        if self.store is None and self.embedder is None and self.fetch is None:
            result = run_crawl(url, max_pages=max_pages, max_depth=max_depth)
        else:
            result = crawl_site(
                url,
                fetch=self.fetch or http_fetch,
                store=self.store,
                embed=self.embedder,
                max_pages=max_pages,
                max_depth=max_depth,
            )
        result["agent"] = self.name
        result["action"] = "ingest"
        return result

    def query(self, text: str) -> dict:
        if self.store is None:
            hits = search_hits(text)
            return {"agent": self.name, "action": "query", "query": text, "hits": hits}
        answer = format_sizheng(text, store=self.store, embedder=self.embedder)
        if answer == "思政资料库不可用":
            raise ConnectionError(answer)
        return {"agent": self.name, "action": "query", "query": text, "answer": answer}

    def run(
        self,
        instruction: str,
        url: str | None = None,
        *,
        max_pages: int = 40,
        max_depth: int = 2,
    ) -> dict:
        target = url or _first_url(instruction)
        if target:
            return self.ingest(target, max_pages=max_pages, max_depth=max_depth)
        return self.query(instruction)


def _first_url(text: str) -> str | None:
    found = _URL.search(text or "")
    if not found:
        return None
    return found.group(0).rstrip("，。,.)）]")
