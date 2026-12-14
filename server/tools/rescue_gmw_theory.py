"""把光明网理论这批被硬规则误拦的正文补进待检库。"""

from __future__ import annotations

import json
import re
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agent.sizheng import MIN_CHARS, chunk_text, extract_html, http_fetch, _hash_page
from agent.sizheng_store import PENDING_COLLECTION, QdrantKnowledgeStore, embed_bge

CRAWL_PATH = Path(__file__).resolve().parents[2] / "shared" / "sizheng_runs" / "gmw_theory_crawl.json"
SKIP_TITLE = ("微视频", "加载更多", "[详情]", "出版发行")
SKIP_URL_MARK = ()


def main() -> int:
    crawl = json.loads(CRAWL_PATH.read_text(encoding="utf-8"))
    targets = [
        item
        for item in crawl.get("results") or []
        if (item.get("dropped") or 0) > 0
        and not any(mark in (item.get("title") or "") for mark in SKIP_TITLE)
        and "微视频" not in (item.get("url") or "")
    ]
    store = QdrantKnowledgeStore(collection=PENDING_COLLECTION)
    summary = {"targets": len(targets), "stored": 0, "skipped": 0, "failed": 0, "results": []}
    for item in targets:
        url = item["url"]
        try:
            got = http_fetch(url)
        except Exception as exc:
            summary["failed"] += 1
            summary["results"].append({"url": url, "ok": False, "reason": str(exc)})
            continue
        if got.status >= 400:
            summary["failed"] += 1
            summary["results"].append({"url": url, "ok": False, "reason": f"HTTP {got.status}"})
            continue
        page = extract_html(got.text[:1_000_000], got.final_url)
        compact = "".join(page.text.split())
        if len(compact) < MIN_CHARS:
            summary["skipped"] += 1
            summary["results"].append({"url": url, "ok": False, "reason": "太短"})
            continue
        # 动态导读/会议简讯等仍可进待检，质检再筛
        digest = _hash_page(page.title, page.text)
        previous = store.page_hash(url)
        if previous == digest:
            summary["skipped"] += 1
            summary["results"].append({"url": url, "ok": True, "reason": "unchanged"})
            continue
        pieces = chunk_text(page.text)
        if not pieces:
            summary["skipped"] += 1
            summary["results"].append({"url": url, "ok": False, "reason": "无正文"})
            continue
        payloads = [f"{page.title}\n{heading}\n{piece}".strip() for heading, piece in pieces]
        vectors = embed_bge(payloads)
        now = datetime.now(timezone.utc).isoformat()
        records = [
            {
                "chunk_index": index,
                "heading": heading,
                "text": piece,
                "vector": vector,
                "category": "思政热点",
                "title": page.title or url,
                "url": url,
                "site": "theory.gmw.cn" if "theory.gmw.cn" in url else "news.gmw.cn",
                "published_at": page.published_at,
                "content_hash": digest,
                "crawled_at": now,
            }
            for index, ((heading, piece), vector) in enumerate(zip(pieces, vectors))
        ]
        store.upsert_page(url, records)
        summary["stored"] += len(records)
        summary["results"].append({"url": url, "title": page.title, "chunks": len(records)})
        print(json.dumps({"title": (page.title or "")[:50], "chunks": len(records)}, ensure_ascii=False))
    out = Path(__file__).resolve().parents[2] / "shared" / "sizheng_runs" / "gmw_theory_rescue.json"
    out.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(json.dumps({k: summary[k] for k in ("targets", "stored", "skipped", "failed")}, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
