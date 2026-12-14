"""查看 12371 待检正文长什么样。"""

from __future__ import annotations

import json
from pathlib import Path
from urllib.parse import urlparse

import httpx

from agent.sizheng_store import PENDING_COLLECTION


def canon(url: str) -> str:
    parts = urlparse(url.strip())
    host = (parts.hostname or "").lower()
    if host.startswith("www."):
        host = host[4:]
    path = (parts.path or "/").rstrip("/")
    return f"{parts.scheme or 'https'}://{host}{path}"


def main() -> None:
    crawl = json.loads(
        (Path(__file__).resolve().parents[2] / "shared" / "sizheng_runs" / "cpc_xxzd_crawl.json").read_text(
            encoding="utf-8"
        )
    )
    want = None
    for item in crawl["results"]:
        if "文联十二大" in item["title"] and (item.get("stored") or 0) > 0:
            want = canon(item["url"])
            break
    print("want", want)
    client = httpx.Client(base_url="http://127.0.0.1:6333", timeout=60, trust_env=False)
    texts = []
    offset = None
    while True:
        body = {"limit": 100, "with_payload": True, "with_vector": False}
        if offset is not None:
            body["offset"] = offset
        result = client.post(f"/collections/{PENDING_COLLECTION}/points/scroll", json=body).json()["result"]
        for point in result.get("points") or []:
            payload = point.get("payload") or {}
            if canon(payload.get("url") or "") == want:
                texts.append(payload.get("text") or "")
        offset = result.get("next_page_offset")
        if not offset:
            break
    full = "\n".join(texts)
    print("chunks", len(texts), "chars", len(full))
    print("---HEAD---")
    print(full[:800])
    print("---MID---")
    print(full[2000:2800] if len(full) > 2000 else full[800:1600])


if __name__ == "__main__":
    main()
