#!/usr/bin/env python
"""Agent 本地验收 CLI（默认 MOCK=1，无需 API Key）。

用法（在 server 目录）：
  set AGENT_MOCK=1
  python tools/agent_cli.py
  python tools/agent_cli.py --topic 廉洁与公私边界 --all-skills

真实模型示例（PowerShell）：
  $env:AGENT_MOCK="0"
  $env:LLM_API_KEY="百炼 API Key"
  python tools/agent_cli.py --topic 廉洁与公私边界
"""

from __future__ import annotations

import argparse
import asyncio
import json
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import config  # noqa: E402,F401  # 先加载本地 .env
os.environ.setdefault("AGENT_MOCK", "1")

from agent.llm import health_info  # noqa: E402
from agent.main_agent import MainAgent  # noqa: E402
from agent.schemas.common import CanvasNode, CourseIntent, MaterialCard, NodeType  # noqa: E402


def build_intent(topic: str, all_skills: bool) -> CourseIntent:
    cards = [
        MaterialCard(
            title="公用经费保管",
            kind="事件卡",
            place="苏区",
            people="青年干部",
            note="课堂讨论公私边界",
            tags=["廉洁", "艰苦奋斗"],
        )
    ]
    nodes = [
        CanvasNode(id="home", type=NodeType.HOME, title="首页"),
        CanvasNode(id="choice", type=NodeType.HISTORY_CHOICE, title="历史抉择"),
    ]
    if all_skills:
        nodes.extend(
            [
                CanvasNode(id="script", type=NodeType.SCRIPT_KILL, title="剧本杀"),
                CanvasNode(id="cinema", type=NodeType.CINEMA, title="时空影院"),
                CanvasNode(id="sandbox", type=NodeType.SANDBOX, title="长征沙盘"),
                CanvasNode(id="lesson", type=NodeType.LESSON_SCRIPT, title="主题讲稿"),
            ]
        )
    return CourseIntent(
        topic=topic,
        learning_goals=["在抉择中理解公私边界", "强调证据与纪律"],
        cards=cards,
        nodes=nodes,
    )


async def main() -> None:
    parser = argparse.ArgumentParser(description="Agent MOCK 验收")
    parser.add_argument("--topic", default="青春守初心 廉洁担使命")
    parser.add_argument("--all-skills", action="store_true")
    parser.add_argument("--regenerate", default="", help="生成后重生成的 node_id")
    args = parser.parse_args()

    agent = MainAgent()
    intent = build_intent(args.topic, args.all_skills)
    print("=== llm ===", json.dumps(health_info(), ensure_ascii=False))

    draft = await agent.generate(intent)
    print("\n=== generate draft_id ===", draft["id"])
    print("nodes:", list(draft.get("nodes", {}).keys()))
    print("errors:", draft.get("errors"))
    print("=== outline ===")
    print(json.dumps(draft.get("outline", {}), ensure_ascii=False, indent=2)[:800])

    if args.regenerate:
        draft = await agent.regenerate(draft["id"], args.regenerate)
        print("\n=== regenerated ===", args.regenerate)

    # validate one content/game config if present
    for prefer in ("lesson_script", "history_choice"):
        matched = False
        for nid, node in draft.get("nodes", {}).items():
            if node.get("type") == prefer and "config" in node:
                vr = agent.validate_payload(prefer, node["config"])
                print(f"\n=== validate {prefer} ===", vr["ok"], vr["errors"])
                matched = True
                break
        if matched:
            break

    final = agent.confirm(draft["id"])
    print("\n=== confirmed ===", final.get("status"), final.get("final_path"))


if __name__ == "__main__":
    asyncio.run(main())
