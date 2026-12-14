from __future__ import annotations

import json
import time
import uuid
from pathlib import Path
from typing import Any

from config import SHARED_DIR

DRAFT_DIR = SHARED_DIR / "agent_drafts"
GENERATED_DIR = SHARED_DIR / "generated"


def _ensure_dirs() -> None:
    DRAFT_DIR.mkdir(parents=True, exist_ok=True)
    GENERATED_DIR.mkdir(parents=True, exist_ok=True)


def new_id(prefix: str = "draft") -> str:
    return f"{prefix}_{int(time.time())}_{uuid.uuid4().hex[:8]}"


def save_draft(draft_id: str, payload: dict[str, Any]) -> Path:
    _ensure_dirs()
    path = DRAFT_DIR / f"{draft_id}.json"
    payload = {**payload, "id": draft_id, "updated_at": time.time(), "status": payload.get("status", "draft")}
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")
    return path


def load_draft(draft_id: str) -> dict[str, Any]:
    path = DRAFT_DIR / f"{draft_id}.json"
    if not path.is_file():
        raise FileNotFoundError(f"草案不存在: {draft_id}")
    return json.loads(path.read_text(encoding="utf-8"))


def confirm_draft(draft_id: str) -> Path:
    data = load_draft(draft_id)
    data["status"] = "final"
    data["confirmed_at"] = time.time()
    save_draft(draft_id, data)
    _ensure_dirs()
    out = GENERATED_DIR / f"{draft_id}.json"
    out.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    return out


def load_golden(name: str) -> dict[str, Any]:
    path = SHARED_DIR / "agent_goldens" / name
    if not path.is_file():
        raise FileNotFoundError(f"黄金样例不存在: {name}")
    return json.loads(path.read_text(encoding="utf-8"))
