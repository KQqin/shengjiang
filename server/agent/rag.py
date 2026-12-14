from __future__ import annotations

import json
from functools import lru_cache
from pathlib import Path

from config import SHARED_DIR

KNOWLEDGE_PATH = SHARED_DIR / "agent_knowledge" / "official_snippets.json"


@lru_cache(maxsize=1)
def _load_snippets() -> list[dict]:
    if not KNOWLEDGE_PATH.is_file():
        return []
    return json.loads(KNOWLEDGE_PATH.read_text(encoding="utf-8"))


def retrieve(query: str, *, limit: int = 4) -> list[dict]:
    """轻量关键词检索；命中少时返回通用片段。"""
    snippets = _load_snippets()
    if not snippets:
        return []
    tokens = [t for t in query.replace("，", " ").replace("、", " ").split() if t]
    if not tokens:
        tokens = list(query)
    scored: list[tuple[int, dict]] = []
    for item in snippets:
        blob = f"{item.get('title', '')} {' '.join(item.get('tags', []))} {item.get('text', '')}"
        score = sum(1 for t in tokens if t in blob)
        for tag in item.get("tags", []):
            if tag in query:
                score += 2
        scored.append((score, item))
    scored.sort(key=lambda x: x[0], reverse=True)
    top = [it for s, it in scored if s > 0][:limit]
    if not top:
        return snippets[: min(limit, len(snippets))]
    return top


def format_context(query: str, *, limit: int = 4) -> str:
    hits = retrieve(query, limit=limit)
    if not hits:
        return "（本地知识库为空；生成内容须标注待人工核史实。）"
    lines = []
    for h in hits:
        lines.append(f"- [{h.get('id')}] {h.get('title')}: {h.get('text')}")
    return "\n".join(lines)
