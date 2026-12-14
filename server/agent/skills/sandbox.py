from __future__ import annotations

import re
from typing import Any

from agent.schemas.common import CourseIntent
from agent.schemas.sandbox import SandboxConfig
from agent.skills.base import BaseSkill


class SandboxSkill(BaseSkill):
    name = "长征沙盘"
    golden_file = "sandbox.json"
    prompt_file = "sandbox.txt"
    schema_cls = SandboxConfig

    def adapt_golden(self, data: dict[str, Any], intent: CourseIntent, node_params: dict[str, Any]) -> dict[str, Any]:
        cloned = super().adapt_golden(data, intent, node_params)
        slug = re.sub(r"[^a-zA-Z0-9]+", "-", intent.topic.strip())[:24].strip("-") or "sandbox"
        cloned["id"] = f"sandbox-{slug}"
        if intent.topic:
            cloned["theme"] = intent.topic
        return cloned
