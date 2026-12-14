from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SHARED_DIR = ROOT / "shared"
FRONTEND_H5_DIR = ROOT / "frontend" / "dist" / "build" / "h5"
SERVER_DIR = Path(__file__).resolve().parent


def _load_dotenv(path: Path) -> None:
    """加载本地 .env；已存在的环境变量优先，不覆盖。"""
    if not path.is_file():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        if not key or key in os.environ:
            continue
        value = value.strip()
        if len(value) >= 2 and value[0] == value[-1] and value[0] in {'"', "'"}:
            value = value[1:-1]
        os.environ[key] = value


_load_dotenv(ROOT / ".env")
_load_dotenv(SERVER_DIR / ".env")

HOST = os.getenv("HOST", "0.0.0.0")
PORT = int(os.getenv("PORT", "3001"))
QDRANT_URL = os.getenv("QDRANT_URL", "http://127.0.0.1:6333")
QDRANT_COLLECTION = os.getenv("QDRANT_COLLECTION", "sizheng")

MAX_PLAYERS = 12
MAX_CONNECTIONS = 13
DEV_MODE = os.getenv("DEV_MODE", "0") == "1"
