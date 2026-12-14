from __future__ import annotations

import re
from typing import Any

from agent.schemas.cinema import CinemaConfig
from agent.schemas.common import CourseIntent
from agent.skills.base import BaseSkill


class CinemaSkill(BaseSkill):
    name = "时空影院"
    golden_file = "cinema.json"
    prompt_file = "cinema.txt"
    schema_cls = CinemaConfig

    def adapt_golden(self, data: dict[str, Any], intent: CourseIntent, node_params: dict[str, Any]) -> dict[str, Any]:
        cloned = super().adapt_golden(data, intent, node_params)
        slug = re.sub(r"[^a-zA-Z0-9]+", "-", intent.topic.strip())[:24].strip("-") or "cinema"
        cloned["id"] = f"cinema-{slug}"
        if intent.topic:
            cloned["theme"] = intent.topic
        return cloned
