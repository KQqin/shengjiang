from __future__ import annotations

from agent.schemas.history_choice import HistoryChoiceConfig
from agent.skills.base import BaseSkill


class HistoryChoiceSkill(BaseSkill):
    name = "历史抉择"
    golden_file = "history_choice_mini.json"
    prompt_file = "history_choice.txt"
    schema_cls = HistoryChoiceConfig
