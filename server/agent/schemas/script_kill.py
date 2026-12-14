from __future__ import annotations

from typing import Any

from pydantic import BaseModel, Field


class Phase(BaseModel):
    id: int
    key: str
    name: str
    displayType: str
    durationSec: int = 300
    showTimer: bool = True
    hostHint: str = ""


class ClueCard(BaseModel):
    id: str
    title: str
    subtitle: str = ""
    category: str = ""
    icon: str = "🔎"
    accent: str = "#8B3A3A"
    seal: str = "证"
    content: str


class VoteField(BaseModel):
    key: str
    label: str
    placeholder: str = ""


class VoteForm(BaseModel):
    fields: list[VoteField]
    referenceAnswer: dict[str, str] = Field(default_factory=dict)


class TruthBlock(BaseModel):
    summary: str
    timeline: list[str] = Field(default_factory=list)
    moral: str = ""


class ScriptRole(BaseModel):
    id: str
    name: str
    gender: str = "男"
    title: str
    tag: str = ""
    group: str = "default"
    introOrder: int = 1
    poster: str = ""
    publicIntro: str
    personalScript: list[str] = Field(default_factory=list)
    secretTasks: list[str] = Field(default_factory=list)
    privateClues: list[str] = Field(default_factory=list)


class ScriptKillConfig(BaseModel):
    """对齐 shared/script-data.json 的可渲染结构。"""

    id: str
    title: str
    subtitle: str = ""
    maxPlayers: int = 12
    maxConnections: int = 13
    phases: list[Phase] = Field(min_length=1)
    displayTypes: dict[str, Any] = Field(default_factory=dict)
    background: str
    incident: dict[str, str]
    publicClues: list[ClueCard] = Field(default_factory=list)
    voteForm: VoteForm
    truth: TruthBlock
    roles: list[ScriptRole] = Field(min_length=1)
