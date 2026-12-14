"""质检中央党校网学习思想库待检页面，只把正文推进正式库。"""

from __future__ import annotations

import json
import re
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agent.sizheng import chunk_sentences
from agent.sizheng_store import PENDING_COLLECTION, QdrantKnowledgeStore, embed_bge

OFFICIAL = "sizheng"
QC_PATH = Path(__file__).resolve().parents[2] / "shared" / "sizheng_qc" / "ccps.json"
CRAWL_PATH = Path(__file__).resolve().parents[2] / "shared" / "sizheng_runs" / "ccps_crawl.json"
CJK = re.compile(r"[\u4e00-\u9fff]")
CUT_MARKS = (
    "（责编：",
    "(责编：",
    "【纠错】",
    "扫码关注中央党校",
    "部门频道",
    "京ICP备",
)


def canon(url: str) -> str:
    parts = urlparse(url.strip())
    host = (parts.hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]
    path = parts.path or "/"
    if path != "/" and path.endswith("/"):
        path = path[:-1]
    return f"https://{host}{path}"


def target_urls() -> set[str]:
    crawl = json.loads(CRAWL_PATH.read_text(encoding="utf-8"))
    return {
        canon(item["url"])
        for item in crawl.get("results") or []
        if (item.get("stored") or 0) > 0
    }


def verdict(title: str, text: str) -> tuple[str, str]:
    title = (title or "").replace("\n", " ").strip()
    if "现任领导" in title and "习近平" not in title:
        return "fail", "机构介绍页。"
    if "来源：" not in text and "来源:" not in text and "新华社" not in text and "习近平" not in title:
        return "fail", "不像讲话或理论正文。"
    return "pass", "中央党校学习思想库正文。去掉导航和页脚后按句重切。"


def clean_body(text: str) -> str:
    # 先定位正文起点，再截尾，避免导航里的“部门频道”提前切断
    start_at = -1
    for marker in ("来源：", "来源:", "新华社"):
        pos = text.find(marker)
        if pos != -1:
            start_at = pos
            break
    if start_at == -1:
        return ""
    text = text[start_at:]
    for mark in ("（责编：", "(责编：", "【纠错】", "扫码关注中央党校", "京ICP备"):
        cut = text.find(mark)
        if cut != -1:
            text = text[:cut]
            break
    body = re.sub(r"\s+", "", text)
    body = re.sub(r"来源：[^作]{0,30}作者：?", "", body, count=1)
    body = re.sub(r"来源:[^作]{0,30}作者:?", "", body, count=1)
    if len(CJK.findall(body)) < 80:
        return ""
    return body


def scroll_targets(client: httpx.Client, urls: set[str]) -> dict[str, list[dict]]:
    grouped: dict[str, list[dict]] = defaultdict(list)
    offset = None
    while True:
        body: dict = {"limit": 100, "with_payload": True, "with_vector": False}
        if offset is not None:
            body["offset"] = offset
        result = client.post(f"/collections/{PENDING_COLLECTION}/points/scroll", json=body).json()["result"]
        for point in result.get("points") or []:
            payload = point.get("payload") or {}
            url = canon(payload.get("url") or "")
            if url in urls:
                grouped[url].append(payload)
        offset = result.get("next_page_offset")
        if not offset:
            return grouped


def main() -> None:
    urls = target_urls()
    client = httpx.Client(base_url="http://127.0.0.1:6333", timeout=60)
    grouped = scroll_targets(client, urls)
    official = QdrantKnowledgeStore(collection=OFFICIAL, vector_size=512)
    report = []
    passed_chunks = 0
    for url, payloads in grouped.items():
        payloads.sort(key=lambda item: item.get("chunk_index") or 0)
        title = (payloads[0].get("title") or "").replace("\n", " ").strip()
        original = "\n".join(item.get("text") or "" for item in payloads)
        decision, reason = verdict(title, original)
        entry = {
            "url": url,
            "title": title,
            "site": payloads[0].get("site"),
            "decision": decision,
            "reason": reason,
            "chunks_in": len(payloads),
        }
        if decision == "pass":
            body = clean_body(original)
            pieces = chunk_sentences(body) if body else []
            if len(body) < 120 or not pieces:
                entry["decision"] = "fail"
                entry["reason"] = "去掉导航后没有足够的正文。"
            else:
                vectors = embed_bge([f"{title}\n{piece}" for piece in pieces])
                now = datetime.now(timezone.utc).isoformat()
                official.upsert_page(
                    url,
                    [
                        {
                            "chunk_index": index,
                            "heading": "",
                            "text": piece,
                            "vector": vector,
                            "category": payloads[0].get("category") or "思政热点",
                            "title": title,
                            "site": payloads[0].get("site") or "ccps.gov.cn",
                            "published_at": payloads[0].get("published_at") or "",
                            "content_hash": f"qc-ccps:{payloads[0].get('content_hash')}",
                            "crawled_at": now,
                        }
                        for index, (piece, vector) in enumerate(zip(pieces, vectors))
                    ],
                )
                entry["chars_out"] = len(body)
                entry["chunks_out"] = len(pieces)
                entry["head"] = body[:60]
                passed_chunks += len(pieces)
        report.append(entry)
    QC_PATH.parent.mkdir(parents=True, exist_ok=True)
    QC_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    passed = [item for item in report if item["decision"] == "pass"]
    failed = [item for item in report if item["decision"] == "fail"]
    print(f"pages={len(report)} targets={len(urls)} pass={len(passed)} fail={len(failed)} chunks={passed_chunks}")
    for item in passed[:10]:
        print("PASS", item["title"][:42], item.get("chars_out"), item.get("head"))
    print("---FAIL sample---")
    for item in failed[:12]:
        print("FAIL", item["title"][:50], item["reason"])


if __name__ == "__main__":
    main()
