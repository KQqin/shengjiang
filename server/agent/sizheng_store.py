"""Qdrant 上的思政集合。用 HTTP 接口，不依赖 gRPC 客户端。

嵌入模型是 BAAI/bge-small-zh-v1.5，512 维。官方说明：
https://github.com/qdrant/fastembed
"""

from __future__ import annotations

import hashlib
import re
import time
import uuid

import httpx

from config import QDRANT_COLLECTION, QDRANT_URL

_model = None
_CJK = re.compile(r"[\u4e00-\u9fff]+")
_WORD = re.compile(r"[A-Za-z0-9]+")
_BM25_K1 = 1.2
DENSE_NAME = "dense"
SPARSE_NAME = "bm25"
PENDING_COLLECTION = "sizheng_pending"


def point_id(url: str, chunk_index: int) -> str:
    return str(uuid.uuid5(uuid.NAMESPACE_URL, f"{url}#{chunk_index}"))


def embed_bge(texts: list[str]) -> list[list[float]]:
    global _model
    if _model is None:
        try:
            from fastembed import TextEmbedding
        except ImportError as exc:
            raise RuntimeError("当前 Python 没有嵌入模型，请用 Python 3.12 运行") from exc
        _model = TextEmbedding("BAAI/bge-small-zh-v1.5")
    return [list(map(float, vector)) for vector in _model.embed(texts)]


def qdrant_status(url: str | None = None) -> str:
    try:
        response = httpx.get(f"{url or QDRANT_URL}/collections", timeout=2, trust_env=False)
        return "up" if response.status_code == 200 else "down"
    except Exception:
        return "down"


def sparse_bm25(text: str) -> dict:
    """中文按单字和相邻两字计词频，拉丁词按整词。Qdrant 的 IDF 修饰补上逆文档频率。"""
    counts: dict[int, int] = {}
    for token in _terms(text):
        index = int.from_bytes(hashlib.blake2s(token.encode("utf-8"), digest_size=4).digest(), "little")
        index &= 0x7FFFFFFF
        counts[index] = counts.get(index, 0) + 1
    indices: list[int] = []
    values: list[float] = []
    for index, tf in sorted(counts.items()):
        indices.append(index)
        values.append(tf * (_BM25_K1 + 1) / (tf + _BM25_K1))
    return {"indices": indices, "values": values}


def _terms(text: str) -> list[str]:
    terms: list[str] = []
    for span in _CJK.findall(text):
        terms.extend(span)
        terms.extend(span[i : i + 2] for i in range(len(span) - 1))
    terms.extend(word.lower() for word in _WORD.findall(text))
    return terms


class QdrantKnowledgeStore:
    def __init__(
        self,
        url: str | None = None,
        collection: str | None = None,
        vector_size: int = 512,
    ) -> None:
        self.url = (url or QDRANT_URL).rstrip("/")
        self.collection = collection or QDRANT_COLLECTION
        self.vector_size = vector_size
        self.http = httpx.Client(base_url=self.url, timeout=30, trust_env=False)

    def _request(self, method: str, path: str, body: dict | None = None) -> dict | None:
        response = None
        for attempt in range(2):
            response = self.http.request(method, path, json=body)
            if response.status_code < 500 or attempt == 1:
                break
            time.sleep(0.3)
        if response is None:
            raise RuntimeError(f"Qdrant {method} {path} 没有响应")
        if response.status_code == 404:
            return None
        if response.status_code >= 400:
            raise RuntimeError(f"Qdrant {method} {path} -> {response.status_code} {response.text[:300]}")
        if not response.content:
            return {}
        data = response.json()
        if isinstance(data, dict) and data.get("status") not in (None, "ok"):
            raise RuntimeError(str(data)[:300])
        return data

    def collection_exists(self) -> bool:
        return self._request("GET", f"/collections/{self.collection}") is not None

    def delete_collection(self) -> None:
        self._request("DELETE", f"/collections/{self.collection}")

    def _ensure(self) -> None:
        current = self._request("GET", f"/collections/{self.collection}")
        if current is not None and not self._hybrid_ready(current):
            if self._points_count(current) == 0:
                self.delete_collection()
                current = None
            else:
                raise RuntimeError(
                    f"集合 {self.collection} 仍是纯向量结构且已有数据，混合检索需要新建集合"
                )
        if current is None:
            self._request(
                "PUT",
                f"/collections/{self.collection}",
                {
                    "vectors": {DENSE_NAME: {"size": self.vector_size, "distance": "Cosine"}},
                    "sparse_vectors": {SPARSE_NAME: {"modifier": "idf"}},
                },
            )
            self._request(
                "PUT",
                f"/collections/{self.collection}/index",
                {"field_name": "url", "field_schema": "keyword"},
            )

    def _hybrid_ready(self, payload: dict) -> bool:
        params = ((payload.get("result") or {}).get("config") or {}).get("params") or {}
        dense = (params.get("vectors") or {}).get(DENSE_NAME) or {}
        sparse = (params.get("sparse_vectors") or {}).get(SPARSE_NAME) or {}
        modifier = str(sparse.get("modifier") or "").lower()
        return int(dense.get("size", -1)) == self.vector_size and modifier == "idf"

    def _points_count(self, payload: dict) -> int:
        return int((payload.get("result") or {}).get("points_count") or 0)

    def page_hash(self, url: str) -> str | None:
        if not self.collection_exists():
            return None
        data = self._request(
            "POST",
            f"/collections/{self.collection}/points/scroll",
            {
                "filter": {"must": [{"key": "url", "match": {"value": url}}]},
                "limit": 1,
                "with_payload": True,
                "with_vector": False,
            },
        )
        points = (data or {}).get("result", {}).get("points", [])
        if not points:
            return None
        return (points[0].get("payload") or {}).get("content_hash")

    def upsert_page(self, url: str, chunks: list[dict]) -> None:
        self._ensure()
        points = [
            {
                "id": point_id(url, chunk["chunk_index"]),
                "vector": {
                    DENSE_NAME: chunk["vector"],
                    SPARSE_NAME: sparse_bm25(
                        f"{chunk.get('title', '')}\n{chunk.get('heading', '')}\n{chunk.get('text', '')}"
                    ),
                },
                "payload": {
                    "category": chunk["category"],
                    "title": chunk["title"],
                    "url": url,
                    "heading": chunk.get("heading", ""),
                    "text": chunk["text"],
                    "site": chunk["site"],
                    "published_at": chunk.get("published_at", ""),
                    "content_hash": chunk["content_hash"],
                    "chunk_index": chunk["chunk_index"],
                    "crawled_at": chunk["crawled_at"],
                },
            }
            for chunk in chunks
        ]
        self._request("PUT", f"/collections/{self.collection}/points?wait=true", {"points": points})
        self._request(
            "POST",
            f"/collections/{self.collection}/points/delete?wait=true",
            {
                "filter": {
                    "must": [
                        {"key": "url", "match": {"value": url}},
                        {"key": "chunk_index", "range": {"gte": len(chunks)}},
                    ]
                }
            },
        )

    def search(self, vector: list[float], limit: int = 4, text: str | None = None) -> list[dict]:
        if not self.collection_exists():
            return []
        sparse = sparse_bm25(text or "")
        if text and sparse["indices"]:
            body = {
                "prefetch": [
                    {"query": vector, "using": DENSE_NAME, "limit": max(limit * 5, 20)},
                    {"query": sparse, "using": SPARSE_NAME, "limit": max(limit * 5, 20)},
                ],
                "query": {"fusion": "rrf"},
                "limit": limit,
                "with_payload": True,
            }
        else:
            body = {
                "query": vector,
                "using": DENSE_NAME,
                "limit": limit,
                "with_payload": True,
            }
        data = self._request("POST", f"/collections/{self.collection}/points/query", body)
        hits = []
        for point in (data or {}).get("result", {}).get("points", []):
            payload = point.get("payload") or {}
            hits.append(
                {
                    "category": payload.get("category", ""),
                    "title": payload.get("title", ""),
                    "url": payload.get("url", ""),
                    "text": payload.get("text", ""),
                }
            )
        return hits
