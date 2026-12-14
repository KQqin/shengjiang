"""质检光明网理论频道待检页面，只把正文推进正式库。"""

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
QC_PATH = Path(__file__).resolve().parents[2] / "shared" / "sizheng_qc" / "gmw_theory.json"
CRAWL_PATH = Path(__file__).resolve().parents[2] / "shared" / "sizheng_runs" / "gmw_theory_crawl.json"
RESCUE_PATH = Path(__file__).resolve().parents[2] / "shared" / "sizheng_runs" / "gmw_theory_rescue.json"
CJK = re.compile(r"[\u4e00-\u9fff]")
CUT_MARKS = (
    "责编：",
    "责编:",
    "相关阅读",
    "光明网版权所有",
    "加载更多",
    "分享到",
    "推荐阅读",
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
    urls: set[str] = set()
    crawl = json.loads(CRAWL_PATH.read_text(encoding="utf-8"))
    for item in crawl.get("results") or []:
        if (item.get("stored") or 0) > 0:
            urls.add(canon(item["url"]))
    if RESCUE_PATH.exists():
        rescue = json.loads(RESCUE_PATH.read_text(encoding="utf-8"))
        for item in rescue.get("results") or []:
            if item.get("chunks"):
                urls.add(canon(item["url"]))
    return urls


def verdict(title: str, text: str) -> tuple[str, str]:
    title = (title or "").replace("\n", " ").strip()
    if any(mark in title for mark in ("微视频", "图个明白", "三分钟看")):
        return "fail", "图解或短视频页，不是完整理论文章。"
    if "入选名单" in title or "公布学术期刊" in title:
        return "fail", "名单公告，不是理论正文。"
    if "新书发布" in title and len(CJK.findall(text)) < 800:
        return "fail", "活动简讯。"
    if "论坛" in title and "举办" in title and "。：" not in text[:2000]:
        # still may have speech content; leave to length check
        pass
    return "pass", "光明网理论正文。去掉导航、分享条和页脚后按句重切。"


def clean_body(text: str) -> str:
    for mark in CUT_MARKS:
        cut = text.find(mark)
        if cut != -1:
            text = text[:cut]
    for marker in ("正在阅读：", "来源：", "来源:"):
        pos = text.find(marker)
        if pos != -1:
            text = text[pos:]
            break
    lines = text.splitlines()
    start = None
    for index, line in enumerate(lines):
        compact = re.sub(r"\s+", "", line)
        if len(CJK.findall(compact)) < 28:
            continue
        if not any(mark in compact for mark in ("。", "！", "？", "；")):
            continue
        if any(
            noise in compact
            for noise in (
                "全部导航",
                "点击右上角",
                "微信好友",
                "朋友圈",
                "请使用浏览器",
                "光明网版权",
                "时政国际时评",
                "正在阅读：",
            )
        ):
            continue
        if compact.startswith("来源：") or compact.startswith("来源:"):
            continue
        start = index
        break
    if start is None:
        return ""
    body = re.sub(r"\s+", "", "".join(lines[start:]))
    body = re.sub(r"来源：[^。]{0,40}", "", body, count=1)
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
                            "site": payloads[0].get("site") or "theory.gmw.cn",
                            "published_at": payloads[0].get("published_at") or "",
                            "content_hash": f"qc-gmw:{payloads[0].get('content_hash')}",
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
