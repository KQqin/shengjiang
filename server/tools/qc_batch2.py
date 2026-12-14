"""质检求是网要闻和共产党员网这批待检页面，只把正文推进正式库。"""

from __future__ import annotations

import json
import re
import sys
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

import httpx

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agent.sizheng import chunk_sentences
from agent.sizheng_store import PENDING_COLLECTION, QdrantKnowledgeStore, embed_bge

OFFICIAL = "sizheng"
QC_PATH = Path(__file__).resolve().parents[2] / "shared" / "sizheng_qc" / "batch2.json"
CJK = re.compile(r"[\u4e00-\u9fff]")
SITES = {"qstheory.cn", "12371.cn"}
QIUSHI_SECTIONS = ("求是网 -", "要闻 -", "求是网评", "政治 -", "经济 -", "社会 -", "文化 -", "求是视频")


def verdict(url: str, title: str) -> tuple[str, str]:
    title = (title or "").replace("\n", " ")
    if "12371.cn" in url:
        if "/ARTI" in url:
            return "pass", "新闻稿正文。去掉栏目菜单、分享条和页脚后再入库。"
        return "fail", "专题页、书目、问卷或栏目导航，不是一篇文章。"
    if any(title.startswith(prefix) for prefix in QIUSHI_SECTIONS):
        return "fail", "求是网栏目或首页，列的是标题，不是文章。"
    return "pass", "求是网新闻或讲话全文。去掉资源导航后按句重切。"


def clean_body(text: str, url: str) -> str:
    cut = text.find("发布时间")
    if cut == -1:
        cut = text.find("推荐阅读")
    if cut != -1 and "12371.cn" in url:
        text = text[:cut]
    lines = text.splitlines()
    start = None
    for index, line in enumerate(lines):
        if len(CJK.findall(line)) < 36:
            continue
        if not any(mark in line for mark in ("。", "！", "？")):
            continue
        if any(noise in line for noise in ("理论资源导航", "共产党员网首页", "用户中心", "组工软件")):
            continue
        start = index
        break
    if start is None:
        return ""
    body = re.sub(r"\s+", "", "".join(lines[start:]))
    if body.count("来源") >= 3:
        return ""
    return body


def scroll_sites(client: httpx.Client) -> dict[str, list[dict]]:
    grouped: dict[str, list[dict]] = defaultdict(list)
    offset = None
    while True:
        body: dict = {"limit": 80, "with_payload": True, "with_vector": False}
        if offset is not None:
            body["offset"] = offset
        result = client.post(f"/collections/{PENDING_COLLECTION}/points/scroll", json=body).json()["result"]
        for point in result.get("points") or []:
            payload = point.get("payload") or {}
            if payload.get("site") in SITES:
                grouped[payload.get("url") or ""].append(payload)
        offset = result.get("next_page_offset")
        if not offset:
            return grouped


def main() -> None:
    client = httpx.Client(base_url="http://127.0.0.1:6333", timeout=60)
    grouped = scroll_sites(client)
    official = QdrantKnowledgeStore(collection=OFFICIAL, vector_size=512)
    report = []
    passed_chunks = 0
    for url, payloads in grouped.items():
        payloads.sort(key=lambda item: item.get("chunk_index") or 0)
        title = (payloads[0].get("title") or "").replace("\n", " ").strip()
        decision, reason = verdict(url, title)
        original = "\n".join(item.get("text") or "" for item in payloads)
        entry = {
            "url": url,
            "title": title,
            "site": payloads[0].get("site"),
            "decision": decision,
            "reason": reason,
            "chunks_in": len(payloads),
        }
        if decision == "pass":
            body = clean_body(original, url)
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
                            "category": payloads[0].get("category") or "新闻",
                            "title": title,
                            "site": payloads[0].get("site") or "",
                            "published_at": payloads[0].get("published_at") or "",
                            "content_hash": f"qc2:{payloads[0].get('content_hash')}",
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
    QC_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    passed = [item for item in report if item["decision"] == "pass"]
    failed = [item for item in report if item["decision"] == "fail"]
    print(f"pages={len(report)} pass={len(passed)} fail={len(failed)} chunks={passed_chunks}")
    for item in passed:
        print("PASS", item["site"], item["head"])
    print("---FAIL sample---")
    for item in failed[:8]:
        print("FAIL", item["title"][:36], item["reason"])


if __name__ == "__main__":
    main()
