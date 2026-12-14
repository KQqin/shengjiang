"""下载并启动本机 Qdrant。只监听 127.0.0.1:6333。"""

from __future__ import annotations

import socket
import subprocess
import sys
import time
import urllib.request
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from config import ROOT

RELEASE = "v1.20.2"
ZIP_NAME = "qdrant-x86_64-pc-windows-msvc.zip"
ZIP_URL = f"https://github.com/qdrant/qdrant/releases/download/{RELEASE}/{ZIP_NAME}"
QDRANT_DIR = ROOT / "tools" / "qdrant"
EXE = QDRANT_DIR / "qdrant.exe"
STORAGE = ROOT / "shared" / "qdrant_storage"
CONFIG = QDRANT_DIR / "config.yaml"


def port_open() -> bool:
    sock = socket.socket()
    sock.settimeout(0.4)
    try:
        sock.connect(("127.0.0.1", 6333))
        return True
    except OSError:
        return False
    finally:
        sock.close()


def ensure_binary() -> None:
    if EXE.is_file():
        return
    QDRANT_DIR.mkdir(parents=True, exist_ok=True)
    archive = QDRANT_DIR / ZIP_NAME
    print(f"下载 {ZIP_URL}")
    urllib.request.urlretrieve(ZIP_URL, archive)
    with zipfile.ZipFile(archive) as packed:
        packed.extractall(QDRANT_DIR)
    if not EXE.is_file():
        found = list(QDRANT_DIR.rglob("qdrant.exe"))
        if not found:
            raise SystemExit("压缩包里没有 qdrant.exe")
        found[0].replace(EXE)


def write_config() -> None:
    STORAGE.mkdir(parents=True, exist_ok=True)
    storage = str(STORAGE).replace("\\", "/")
    CONFIG.write_text(
        "\n".join(
            [
                "log_level: INFO",
                "service:",
                "  host: 127.0.0.1",
                "  http_port: 6333",
                "  grpc_port: 6334",
                "storage:",
                f"  storage_path: {storage}",
                "",
            ]
        ),
        encoding="utf-8",
    )


def main() -> int:
    ensure_binary()
    write_config()
    if port_open():
        print("Qdrant 已在 127.0.0.1:6333")
        return 0
    subprocess.Popen(
        [str(EXE), "--config-path", str(CONFIG)],
        cwd=str(QDRANT_DIR),
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    for _ in range(40):
        if port_open():
            print("Qdrant 已启动 127.0.0.1:6333")
            return 0
        time.sleep(0.25)
    raise SystemExit("Qdrant 没有在 6333 端口起来")


if __name__ == "__main__":
    raise SystemExit(main())
