"""把一个站点抓进思政内容库。在 server 目录执行：python tools/crawl_sizheng.py <url>"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from agent.web_agent import WebAgent


def main() -> int:
    if len(sys.argv) < 2:
        print("用法: python tools/crawl_sizheng.py <站点地址>")
        return 2
    result = WebAgent().ingest(sys.argv[1])
    print(json.dumps(result, ensure_ascii=False, indent=2))
    return 0 if result.get("ok") else 1


if __name__ == "__main__":
    raise SystemExit(main())
