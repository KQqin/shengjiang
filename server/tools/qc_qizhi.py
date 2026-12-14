"""质检旗帜网待检页面，只把正文推进正式库。"""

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
QC_PATH = Path(__file__).resolve().parents[2] / "shared" / "sizheng_qc" / "qizhi.json"
CRAWL_PATH = Path(__file__).resolve().parents[2] / "shared" / "sizheng_runs" / "qizhi_crawl.json"
CJK = re.compile(r"[\u4e00-\u9fff]")
CUT_MARKS = (
    "中央纪委国家监委中央组织部",
    "中央和国家机关工委旗帜杂志社版权所有",
    "转载请注明来源",
    "京ICP备",
    "违法和不良信息举报电话",
    "投稿邮箱：",
    "(编辑：",
    "（编辑：",
)
SOFT = (
    "电视专题片",
    "表彰会",
    "座谈会在京召开",
    "推进会在京召开",
    "集体廉政谈话",
    "公开通报",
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


def verdict(title: str, text: str) -> tuple[str, str]:
    title = (title or "").replace("\n", " ").strip()
    if any(mark in title for mark in SOFT):
        return "fail", "会议短讯、专题片或活动页，不是理论正文。"
    if any(mark in title for mark in ("图解", "[视频]", "学习日历", "重要活动")):
        return "fail", "课件、视频、日历或活动简讯页。"
    return "pass", "旗帜网正文。去掉导航和版权页脚后按句重切。"


START_MARKS = (
    "全文如下——",
    "全文如下—",
    "全文如下",
    "近日，",
    "近日,",
    "在中国共产党成立",
    "现代化产业体系是",
    "党的二十届",
    "党的各级组织是",
    "深入学习贯彻习近平总书记关于",
)
END_MARKS = CUT_MARKS + (
    "北京上海天津重庆",
    "河北山西内蒙古",
    "紫光阁微博",
    "旗帜微平台",
    "旗帜网>>",
    "旗帜网＞＞",
    "首页走近工委",
)


def _drop_org_sidebars(compact: str) -> str:
    """去掉左右栏机关单位名单，保留会议/理论正文。"""
    guard = 0
    while guard < 12 and "中央纪委国家监委" in compact:
        guard += 1
        i = compact.find("中央纪委国家监委")
        window = compact[i : i + 5000]
        resume = re.search(
            r"(近日[，,]|会议认为|会议强调|会议指出|会议要求|党的二十[届大]|在中国共产党成立|"
            r"现代化产业体系|深入学习贯彻|完善党的各级组织|坚持以人民为中心)",
            window[80:] if len(window) > 80 else window,
        )
        if resume:
            offset = (80 + resume.start()) if len(window) > 80 else resume.start()
            compact = compact[:i] + window[offset:]
            continue
        end = re.search(
            r"(北京上海天津重庆|旗帜网>>|旗帜网＞＞|中央和国家机关工委旗帜杂志社版权所有|投稿邮箱)",
            window,
        )
        if end:
            compact = compact[:i] + window[end.end() :]
        else:
            compact = compact[:i] + window[min(2800, len(window)) :]
    return compact


def clean_body(text: str) -> str:
    compact = re.sub(r"\s+", "", text)
    compact = _drop_org_sidebars(compact)
    start = None
    for marker in START_MARKS:
        pos = compact.find(marker)
        if pos == -1:
            continue
        if marker.startswith("全文如下"):
            pos = pos + len(marker)
        if start is None or pos < start:
            start = pos
    if start is None:
        # 退一步：找第一处含句号且足够长的理论句
        m = re.search(r"[\u4e00-\u9fff]{20,}[。！？]", compact)
        start = m.start() if m else 0
    compact = compact[start:]
    for mark in END_MARKS:
        cut = compact.find(mark)
        if cut != -1 and cut > 80:
            compact = compact[:cut]
            break
    # 残留机关名单再清一次
    compact = _drop_org_sidebars(compact)
    for mark in END_MARKS:
        cut = compact.find(mark)
        if cut != -1 and cut > 80:
            compact = compact[:cut]
            break
    if compact.startswith("(编辑") or compact.startswith("（编辑"):
        return ""
    if "中央纪委国家监委中央组织部" in compact[:200]:
        return ""
    if compact.count("。") < 2:
        return ""
    return compact if len(CJK.findall(compact)) >= 180 else ""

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
                            "site": payloads[0].get("site") or "qizhiwang.org.cn",
                            "published_at": payloads[0].get("published_at") or "",
                            "content_hash": f"qc-qizhi:{payloads[0].get('content_hash')}",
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
