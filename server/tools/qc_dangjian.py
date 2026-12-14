"""质检党建网待检页面，只把正文推进正式库。"""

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
QC_PATH = Path(__file__).resolve().parents[2] / "shared" / "sizheng_qc" / "dangjian.json"
CRAWL_PATH = Path(__file__).resolve().parents[2] / "shared" / "sizheng_runs" / "dangjian_crawl.json"
CJK = re.compile(r"[\u4e00-\u9fff]")
CUT_MARKS = (
    "分享到",
    "一键分享",
    "党建网出品",
    "QQ空间",
    "新浪微博",
    "相关阅读",
)
SOFT = (
    "文旅",
    "双年展",
    "流行语",
    "黄酒",
    "秋假",
    "吃巴适",
    "会谈",
    "会见",
    "陪同",
    "见面交流",
    "数据显示",
)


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


def verdict(url: str, title: str, text: str) -> tuple[str, str]:
    title = (title or "").replace("\n", " ").strip()
    path = urlparse(url).path or ""
    if any(mark in title for mark in ("流行语", "双年展", "黄酒", "秋假", "吃巴适")):
        return "fail", "文旅或娱乐软文，不是党建理论正文。"
    if any(sec in path for sec in ("/djyl/", "/xxy/", "/xxyd/")):
        return "pass", "党建言论或学习语正文。去掉导航和分享条后按句重切。"
    if any(mark in title for mark in ("会谈", "会见", "陪同", "见面交流", "数据显示")):
        return "fail", "外事活动或数据简讯，不是理论文章。"
    if "出版发行" in title and len(CJK.findall(text)) < 600:
        return "fail", "出版简讯。"
    # 校园党建、机关党建、党史、要论等保留；纯文旅案例淘汰
    soft_hits = sum(1 for mark in SOFT if mark in title)
    theory_hits = sum(
        1
        for mark in ("党建", "党性", "思政", "习近平", "全面从严", "民主集中", "干部", "组织", "长征", "党史", "监督", "学习语")
        if mark in title or mark in text[:800]
    )
    if soft_hits and theory_hits == 0:
        return "fail", "文旅软文或活动报道，不是党建理论正文。"
    return "pass", "党建网正文。去掉导航和分享条后按句重切。"


def clean_body(text: str) -> str:
    for mark in CUT_MARKS:
        cut = text.find(mark)
        if cut != -1:
            text = text[:cut]
    for marker in ("发表时间：", "来源：", "来源:"):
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
        if not any(mark in compact for mark in ("。", "！", "？", "；", "：")):
            continue
        if any(
            noise in compact
            for noise in (
                "在线投稿",
                "《党建》杂志社",
                "中共中央宣传部主管",
                "分享到",
                "一键分享",
                "党建网出品",
            )
        ):
            continue
        if compact.startswith("发表时间") or compact.startswith("来源：") or compact.startswith("来源:"):
            continue
        start = index
        break
    if start is None:
        return ""
    body = re.sub(r"\s+", "", "".join(lines[start:]))
    body = re.sub(r"来源：[^。]{0,40}", "", body, count=1)
    body = re.sub(r"发表时间：\d{4}-\d{2}-\d{2}", "", body, count=1)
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
        decision, reason = verdict(url, title, original)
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
                            "site": payloads[0].get("site") or "dangjian.cn",
                            "published_at": payloads[0].get("published_at") or "",
                            "content_hash": f"qc-dj:{payloads[0].get('content_hash')}",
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
