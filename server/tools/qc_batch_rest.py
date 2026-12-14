"""批量质检：ccdi_llxx / wenming_zyh / cpc_xxzd。"""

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
        "name": "ccdi_llxx",
        "crawl": ROOT / "shared" / "sizheng_runs" / "ccdi_llxx_crawl.json",
        "qc": ROOT / "shared" / "sizheng_qc" / "ccdi_llxx.json",
        "soft": ("图解", "视频", "一图读懂"),
        "cuts": ("责任编辑", "相关阅读", "网站地图", "中央纪委国家监委网站版权所有", "扫一扫"),
        "site_default": "ccdi.gov.cn",
    },
    {
        "name": "wenming_zyh",
        "crawl": ROOT / "shared" / "sizheng_runs" / "wenming_zyh_crawl.json",
        "qc": ROOT / "shared" / "sizheng_qc" / "wenming_zyh.json",
        "soft": ("图解", "视频", "研修班举办"),
        "cuts": ("责任编辑", "相关阅读", "中国文明网版权所有", "扫一扫", "网站地图"),
        "site_default": "wenming.cn",
    },
    {
        "name": "cpc_xxzd",
        "crawl": ROOT / "shared" / "sizheng_runs" / "cpc_xxzd_crawl.json",
        "qc": ROOT / "shared" / "sizheng_qc" / "cpc_xxzd.json",
        "soft": ("图解", "视频", "贺信", "会见", "迎接", "抵达", "祝酒辞", "任免驻外大使", "致电祝贺", "茶叙", "互致贺电"),
        "cuts": (
            "责任编辑",
            "相关阅读",
            "共产党员网版权所有",
            "扫一扫",
            "网站地图",
            "打印本页",
            "发布时间",
            "推荐阅读",
        ),
        "site_default": "12371.cn",
        "noise": ("共产党员网首页", "用户中心", "组工软件", "我的投稿", "思想理论党章党规"),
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
    scheme = parts.scheme or "https"
    return f"{scheme}://{host}{path}"


def targets(path: Path) -> set[str]:
    crawl = json.loads(path.read_text(encoding="utf-8"))
    return {canon(item["url"]) for item in crawl.get("results") or [] if (item.get("stored") or 0) > 0}


def clean_body(text: str, cuts: tuple[str, ...], noise: tuple[str, ...] = (), site: str = "") -> str:
    if "12371" in site or "共产党员网" in text[:200]:
        for marker in (
            "各位代表，同志们，朋友们",
            "同志们，朋友们：",
            "同志们：",
            "女士们，先生们，朋友们",
            "新华社北京",
            "新华社电",
        ):
            pos = text.find(marker)
            if pos != -1:
                text = text[pos:]
                break
        else:
            m = re.search(r"（20\d{2}年\d{1,2}月\d{1,2}日）", text)
            if m:
                text = text[m.end() :]
    for mark in cuts:
        cut = text.find(mark)
        if mark == "发布时间" and cut != -1 and cut < 800:
            text = text[cut:]
            continue
        if cut != -1 and cut > 160:
            text = text[:cut]
            break
    for mark in ("共产党员网 版权所有", "关于我们", "下载说明", "收听本文"):
        cut = text.find(mark)
        if cut != -1 and cut > 120:
            # 版权在文末；下载说明在文前则丢掉前面
            if mark == "下载说明" and cut < 400:
                continue
            if mark in ("共产党员网 版权所有", "关于我们") and cut > 200:
                text = text[:cut]
    default_noise = (
        "责任编辑",
        "相关阅读",
        "网站地图",
        "打印本页",
        "扫一扫",
        "版权所有",
        "共产党员网首页",
        "用户中心",
        "组工软件",
        "手机版欢迎使用",
        "课件资源",
        "观摩交流",
    )
    skip_noise = default_noise + noise
    lines = text.splitlines()
    start = None
    for index, line in enumerate(lines):
        compact = re.sub(r"\s+", "", line)
        if len(CJK.findall(compact)) < 20:
            continue
        if not any(mark in compact for mark in ("。", "！", "？", "；", "：")):
            continue
        if any(n in compact for n in skip_noise):
            continue
        if compact.startswith("来源：") or compact.startswith("来源:"):
            continue
        start = index
        break
    if start is None:
        compact = re.sub(r"\s+", "", text)
        for n in skip_noise:
            compact = compact.replace(n, "")
        return compact if len(CJK.findall(compact)) >= 180 and compact.count("。") >= 2 else ""
    body = re.sub(r"\s+", "", "".join(lines[start:]))
    if any(n in body[:100] for n in ("共产党员网", "组工软件", "手机版欢迎", "课件资源")):
        return ""
    if body.count("。") < 2:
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
            body = clean_body(
                original,
                tuple(job["cuts"]),
                tuple(job.get("noise") or ()),
                site=job.get("site_default") or "",
            )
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
    for item in [x for x in report if x["decision"] == "pass"][:5]:
        print(" PASS", item["title"][:40], item.get("chars_out"), item.get("head"))
    for item in [x for x in report if x["decision"] == "fail"][:5]:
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
