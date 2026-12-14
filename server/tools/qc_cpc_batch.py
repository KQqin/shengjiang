"""把已抓取的党史批次做质检：不过的留在待检库，通过的正文才进正式库。

这次质检是对着 39 个页面逐份看过之后做的。栏目首页、名录、报刊导航、
数据库筛选页和文件目录不进正式库。党史文章去掉登录框、播报条、版权和推荐阅读，
再按句号重切，避免从一句史实中间切开。
"""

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
from agent.sizheng_store import (
    PENDING_COLLECTION,
    QdrantKnowledgeStore,
    embed_bge,
)

OFFICIAL = "sizheng"
ROOT = Path(__file__).resolve().parents[2]
QC_PATH = ROOT / "shared" / "sizheng_qc" / "1045ebf1c44e.json"
CJK = re.compile(r"[\u4e00-\u9fff]")
TAIL_MARKERS = ("分享到：", "分享到:", "推荐阅读", "人 民 网 版 权", "人 民 网 股 份")
NOISE = ("登录", "通行证", "点击播报", "立即注册")


def verdict(url: str, title: str) -> tuple[str, str]:
    title = title or ""
    if "/n1/2026/" in url and "党史" in title:
        return "pass", "党史正文。去掉登录、播报、版权和推荐阅读，按句重切后入库。"
    if "报刊导航" in title:
        return "fail", "报刊名单，没有文章正文。"
    if "政要资料库" in title:
        return "fail", "人名职务名录，不是史料正文。"
    if url.rstrip("/").endswith("cpc.people.com.cn") or url.rstrip("/").endswith("/BIG5"):
        return "fail", "网站首页，全是栏目导航。"
    if "数据库" in title:
        return "fail", "检索筛选页，不是文献正文。"
    if "中央文件" in title:
        return "fail", "文件目录和导语，不是文件全文。"
    return "fail", "栏目列表或视频页，抽出来的是导航和页脚。"


def clean_article_body(text: str) -> str:
    for marker in TAIL_MARKERS:
        pos = text.find(marker)
        if pos != -1:
            text = text[:pos]
    start = None
    lines = text.splitlines()
    for index, line in enumerate(lines):
        if len(CJK.findall(line)) < 40:
            continue
        if not any(mark in line for mark in ("。", "！", "？")):
            continue
        if any(noise in line for noise in (*NOISE, "官网")):
            continue
        start = index
        break
    if start is None:
        return ""
    return re.sub(r"\s+", "", "".join(lines[start:]))


def scroll_all(client: httpx.Client, collection: str, with_vector: bool) -> list[dict]:
    offset = None
    points: list[dict] = []
    while True:
        body: dict = {"limit": 64, "with_payload": True, "with_vector": with_vector}
        if offset is not None:
            body["offset"] = offset
        result = client.post(f"/collections/{collection}/points/scroll", json=body).json()["result"]
        points.extend(result.get("points") or [])
        offset = result.get("next_page_offset")
        if not offset:
            return points


def copy_pending(client: httpx.Client, points: list[dict]) -> None:
    pending = QdrantKnowledgeStore(collection=PENDING_COLLECTION, vector_size=512)
    pending._ensure()
    copied = [
        {"id": point["id"], "vector": point["vector"], "payload": point.get("payload") or {}}
        for point in points
    ]
    for start in range(0, len(copied), 32):
        client.put(
            f"/collections/{PENDING_COLLECTION}/points?wait=true",
            json={"points": copied[start : start + 32]},
        )


def main() -> None:
    client = httpx.Client(base_url="http://127.0.0.1:6333", timeout=60)
    pending_info = client.get(f"/collections/{PENDING_COLLECTION}")
    if pending_info.status_code == 200 and (pending_info.json().get("result") or {}).get("points_count"):
        raw = scroll_all(client, PENDING_COLLECTION, with_vector=False)
    else:
        raw = scroll_all(client, OFFICIAL, with_vector=True)
        if not raw:
            raise SystemExit("没有待检页面")
        copy_pending(client, raw)
        raw = scroll_all(client, PENDING_COLLECTION, with_vector=False)
    grouped: dict[str, list[dict]] = defaultdict(list)
    for point in raw:
        payload = point.get("payload") or {}
        grouped[payload.get("url") or ""].append(payload)

    official = QdrantKnowledgeStore(collection=OFFICIAL, vector_size=512)
    client.post(
        f"/collections/{OFFICIAL}/points/delete?wait=true",
        json={"filter": {"must": [{"key": "site", "match": {"value": "cpc.people.com.cn"}}]}},
    )

    report = []
    passed_chunks = 0
    for url, payloads in grouped.items():
        payloads.sort(key=lambda item: item.get("chunk_index") or 0)
        title = payloads[0].get("title") or ""
        decision, reason = verdict(url, title)
        original = "\n".join(item.get("text") or "" for item in payloads)
        entry = {
            "url": url,
            "title": title.strip(),
            "decision": decision,
            "reason": reason,
            "chunks_in": len(payloads),
            "chars_in": len(original),
        }
        if decision == "pass":
            body = clean_article_body(original)
            pieces = chunk_sentences(body)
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
                            "category": "史实",
                            "title": title.strip(),
                            "site": "cpc.people.com.cn",
                            "published_at": payloads[0].get("published_at") or "",
                            "content_hash": f"qc:{payloads[0].get('content_hash')}",
                            "crawled_at": now,
                        }
                        for index, (piece, vector) in enumerate(zip(pieces, vectors))
                    ],
                )
                entry["chars_out"] = len(body)
                entry["chunks_out"] = len(pieces)
                entry["head"] = body[:80]
                passed_chunks += len(pieces)
        report.append(entry)

    QC_PATH.parent.mkdir(parents=True, exist_ok=True)
    QC_PATH.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    passed = [item for item in report if item["decision"] == "pass"]
    failed = [item for item in report if item["decision"] == "fail"]
    print(f"pass_pages={len(passed)} fail_pages={len(failed)} official_chunks={passed_chunks}")
    for item in failed:
        print("FAIL", item["title"], item["reason"])
    for item in passed[:3]:
        print("PASS", item["title"], item.get("head"))


if __name__ == "__main__":
    main()
