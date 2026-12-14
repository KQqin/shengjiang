from __future__ import annotations

from enum import Enum
from typing import Any

from pydantic import BaseModel, Field


class NodeType(str, Enum):
    HOME = "home"
    HISTORY_CHOICE = "history_choice"
    SCRIPT_KILL = "script_kill"
    CINEMA = "cinema"
    SANDBOX = "sandbox"
    LESSON_SCRIPT = "lesson_script"


class MaterialCard(BaseModel):
    title: str
    kind: str = Field(description="人物卡/事件卡/地点卡/金句卡/多媒体卡")
    place: str = ""
    people: str = ""
    note: str = ""
    tags: list[str] = Field(default_factory=list)


class CanvasNode(BaseModel):
    id: str
    type: NodeType
    title: str = ""
    params: dict[str, Any] = Field(default_factory=dict)


class CourseIntent(BaseModel):
    topic: str
    learning_goals: list[str] = Field(default_factory=list)
    cards: list[MaterialCard] = Field(default_factory=list)
    nodes: list[CanvasNode] = Field(default_factory=list)
    extra: str = ""


class OutlineNodePlan(BaseModel):
    node_id: str
    type: NodeType
    role: str
    summary: str


class CourseOutline(BaseModel):
    topic: str
    home_copy: str
    learning_goals: list[str] = Field(default_factory=list)
    node_plans: list[OutlineNodePlan] = Field(default_factory=list)
    notes: str = "草案，须教师确认后再生成配置。"
    unverified: bool = False
