from __future__ import annotations

from typing import Any

from agent.schemas.common import CourseIntent
from agent.schemas.lesson_script import LessonScriptConfig
from agent.skills.base import BaseSkill


class LessonScriptSkill(BaseSkill):
    name = "主题讲稿"
    golden_file = "lesson_script_mini.json"
    prompt_file = "lesson_script.txt"
    schema_cls = LessonScriptConfig

    def adapt_golden(self, data: dict[str, Any], intent: CourseIntent, node_params: dict[str, Any]) -> dict[str, Any]:
        cloned = super().adapt_golden(data, intent, node_params)
        if intent.topic:
            cloned["title"] = intent.topic
            cloned["opening"] = f"同学们，今天我们围绕「{intent.topic}」一起来辨明公私边界。"
        return cloned
