"""质检广度批次：xinhua_xhll / people_dangjian / cctv_theory。"""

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
CJK = re.compile(r"[\u4e00-\u9fff]")
ROOT = Path(__file__).resolve().parents[2]
JOBS = [
    {
        "name": "xinhua_xhll",
        "crawl": ROOT / "shared" / "sizheng_runs" / "xinhua_xhll_crawl.json",
        "qc": ROOT / "shared" / "sizheng_qc" / "xinhua_xhll.json",
        "soft": ("图解", "视频", "短视频", "漫谈斯理", "人间至味", "一碗面", "盒饭摊", "跨省赶大集"),
        "cuts": ("责任编辑", "相关新闻", "版权声明", "新华网版权所有", "扫一扫"),
        "site_default": "xinhuanet.com",
    },
    {
        "name": "people_dangjian",
        "crawl": ROOT / "shared" / "sizheng_runs" / "people_dangjian_crawl.json",
        "qc": ROOT / "shared" / "sizheng_qc" / "people_dangjian.json",
        "soft": ("图解", "视频", "党徽党旗图案"),
        "cuts": ("责任编辑", "相关推荐", "人民网版权所有", "扫一扫", "登录"),
        "site_default": "dangjian.people.com.cn",
    },
    {
        "name": "cctv_theory",
        "crawl": ROOT / "shared" / "sizheng_runs" / "cctv_theory_crawl.json",
        "qc": ROOT / "shared" / "sizheng_qc" / "cctv_theory.json",
        "soft": ("图解", "视频", "团拜会", "春晚", "年货", "年画", "串门", "夜行侠", "高铁飞驰", "绕地球"),
        "cuts": ("责任编辑", "相关阅读", "央视网版权所有", "扫一扫"),
        "site_default": "theory.cctv.com",
    },
]


def canon(url: str) -> str:
    parts = urlparse(url.strip())
    host = (parts.hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]
    path = parts.path or "/"
    if path != "/" and path.endswith("/"):
        path = path[:-1]
    return f"{parts.scheme or 'http'}://{host}{path}"


def targets(path: Path) -> set[str]:
    crawl = json.loads(path.read_text(encoding="utf-8"))
    return {canon(item["url"]) for item in crawl.get("results") or [] if (item.get("stored") or 0) > 0}


def clean_body(text: str, cuts: tuple[str, ...]) -> str:
    for mark in cuts:
        cut = text.find(mark)
        if cut != -1 and cut > 160:
            text = text[:cut]
            break
    lines = text.splitlines()
    start = None
    for index, line in enumerate(lines):
        compact = re.sub(r"\s+", "", line)
        if len(CJK.findall(compact)) < 28:
            continue
        if not any(mark in compact for mark in ("。", "！", "？", "；")):
            continue
        if any(n in compact for n in ("责任编辑", "相关新闻", "相关推荐", "版权所有", "扫一扫", "登录")):
            continue
        if compact.startswith("来源：") or compact.startswith("来源:"):
            continue
        start = index
        break
    if start is None:
        compact = re.sub(r"\s+", "", text)
        for mark in cuts:
            cut = compact.find(mark)
            if cut != -1 and cut > 160:
                compact = compact[:cut]
                break
        return compact if len(CJK.findall(compact)) >= 180 else ""
    return re.sub(r"\s+", "", "".join(lines[start:]))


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


def run_job(job: dict, official: QdrantKnowledgeStore, client: httpx.Client) -> None:
    if not job["crawl"].exists():
        print("skip missing", job["name"])
        return
    urls = targets(job["crawl"])
    grouped = scroll_targets(client, urls)
    report = []
    passed_chunks = 0
    for url, payloads in grouped.items():
        payloads.sort(key=lambda item: item.get("chunk_index") or 0)
        title = (payloads[0].get("title") or "").replace("\n", " ").strip()
        original = "\n".join(item.get("text") or "" for item in payloads)
        decision, reason = "pass", f"{job['name']} 正文"
        if any(mark in title for mark in job["soft"]):
            decision, reason = "fail", "图解/视频/短讯"
        entry = {
            "url": url,
            "title": title,
            "site": payloads[0].get("site"),
            "decision": decision,
            "reason": reason,
            "chunks_in": len(payloads),
        }
        if decision == "pass":
            body = clean_body(original, tuple(job["cuts"]))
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
                            "site": payloads[0].get("site") or job["site_default"],
                            "published_at": payloads[0].get("published_at") or "",
                            "content_hash": f"qc-{job['name']}:{payloads[0].get('content_hash')}",
                            "crawled_at": now,
                        }
                        for index, (piece, vector) in enumerate(zip(pieces, vectors))
                    ],
                )
                entry["chars_out"] = len(body)
                entry["chunks_out"] = len(pieces)
                entry["head"] = body[:50]
                passed_chunks += len(pieces)
        report.append(entry)
    job["qc"].parent.mkdir(parents=True, exist_ok=True)
    job["qc"].write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    passed = sum(1 for item in report if item["decision"] == "pass")
    failed = sum(1 for item in report if item["decision"] == "fail")
    print(f"[{job['name']}] pages={len(report)} targets={len(urls)} pass={passed} fail={failed} chunks={passed_chunks}")
    for item in [x for x in report if x["decision"] == "pass"][:4]:
        print(" PASS", item["title"][:40], item.get("chars_out"), item.get("head"))
    for item in [x for x in report if x["decision"] == "fail"][:4]:
        print(" FAIL", item["title"][:40], item["reason"])


def main() -> None:
    only = set(sys.argv[1:]) if len(sys.argv) > 1 else None
    client = httpx.Client(base_url="http://127.0.0.1:6333", timeout=60, trust_env=False)
    official = QdrantKnowledgeStore(collection=OFFICIAL, vector_size=512)
    for job in JOBS:
        if only and job["name"] not in only:
            continue
        run_job(job, official, client)
    for name in (OFFICIAL, PENDING_COLLECTION):
        count = client.get(f"/collections/{name}").json()["result"]["points_count"]
        print(name, count)


if __name__ == "__main__":
    main()
