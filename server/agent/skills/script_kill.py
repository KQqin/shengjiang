from __future__ import annotations

import re
from typing import Any

from agent.schemas.common import CourseIntent
from agent.schemas.script_kill import ScriptKillConfig
from agent.skills.base import BaseSkill


class ScriptKillSkill(BaseSkill):
    name = "红色剧本杀"
    golden_file = "script_kill_mini.json"
    prompt_file = "script_kill.txt"
    schema_cls = ScriptKillConfig

    def adapt_golden(self, data: dict[str, Any], intent: CourseIntent, node_params: dict[str, Any]) -> dict[str, Any]:
        cloned = super().adapt_golden(data, intent, node_params)
        slug = re.sub(r"[^a-zA-Z0-9]+", "-", intent.topic.strip())[:24].strip("-") or "demo"
        cloned["id"] = f"script-{slug}"
        if intent.topic:
            cloned["subtitle"] = intent.topic
        players = int(node_params.get("maxPlayers") or cloned.get("maxPlayers") or 4)
        cloned["maxPlayers"] = players
        cloned["maxConnections"] = players + 1
        return cloned
