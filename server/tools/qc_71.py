"""质检宣讲家网待检页面，只把正文推进正式库。"""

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
QC_PATH = Path(__file__).resolve().parents[2] / "shared" / "sizheng_qc" / "71.json"
CRAWL_PATH = Path(__file__).resolve().parents[2] / "shared" / "sizheng_runs" / "71_crawl.json"
CJK = re.compile(r"[\u4e00-\u9fff]")
CUT_MARKS = (
    "作者 |",
    "责编 |",
    "校对 |",
    "（转载请注明来源",
    "(转载请注明来源",
    "宣讲家网评论征稿",
    "本文关键词",
    "相关阅读",
    "Copyright ©",
)
SOFT = ("致电祝贺", "常务会议", "诗和远方", "旅游强国", "野生动物")


def canon(url: str) -> str:
    parts = urlparse(url.strip())
    host = (parts.hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]
    path = parts.path or "/"
    if path != "/" and path.endswith("/"):
        path = path[:-1]
    return f"http://{host}{path}"


def target_urls() -> set[str]:
    crawl = json.loads(CRAWL_PATH.read_text(encoding="utf-8"))
    return {
        canon(item["url"])
        for item in crawl.get("results") or []
        if (item.get("stored") or 0) > 0
    }


def verdict(title: str, text: str) -> tuple[str, str]:
    title = (title or "").replace("\n", " ").strip()
    if any(mark in title for mark in SOFT):
        return "fail", "外事简讯、会议短讯或软文，不是理论正文。"
    if any(mark in title for mark in ("课件", "短视频", "图解", "[视频]", "学习日历", "重要活动")):
        return "fail", "课件、视频、日历或活动简讯页。"
    return "pass", "宣讲家网正文。去掉导航和征稿页脚后按句重切。"


def clean_body(text: str) -> str:
    # 先截尾，避免征稿区和相关阅读污染
    for mark in CUT_MARKS:
        cut = text.find(mark)
        if cut != -1 and cut > 200:
            text = text[:cut]
            break
    for marker in ("编者按：", "编者按:"):
        pos = text.find(marker)
        if pos != -1 and pos < 8000:
            text = text[pos:]
            break
    lines = text.splitlines()
    start = None
    for index, line in enumerate(lines):
        compact = re.sub(r"\s+", "", line)
        if len(CJK.findall(compact)) < 36:
            continue
        if not any(mark in compact for mark in ("。", "！", "？")):
            continue
        if any(
            noise in compact
            for noise in (
                "我要评论",
                "字号：",
                "宣讲家网评论征稿",
                "相关阅读",
                "京ICP备",
                "Copyright",
                "首页>",
                "文库_宣讲家网",
                "责任编辑",
                "最新推荐",
            )
        ):
            continue
        start = index
        break
    if start is None:
        return ""
    body = re.sub(r"\s+", "", "".join(lines[start:]))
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
            if len(body) < 180 or not pieces:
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
                            "site": payloads[0].get("site") or "71.cn",
                            "published_at": payloads[0].get("published_at") or "",
                            "content_hash": f"qc-71:{payloads[0].get('content_hash')}",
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
