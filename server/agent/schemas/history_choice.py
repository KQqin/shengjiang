from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field, model_validator

Mark = Literal["正向", "摇摆", "失范"]


class ChoiceOption(BaseModel):
    key: Literal["A", "B", "C"]
    text: str
    deduction: str
    mark: Mark
    branch: str | None = None
    node: str | None = None
    deductionImage: str = ""


class ChoiceBeat(BaseModel):
    story: str
    options: list[ChoiceOption] = Field(min_length=3, max_length=3)
    sceneImage: str = ""


class EndingRule(BaseModel):
    id: str
    rule: str
    summary: str
    image: str = ""


class HistoryCharacter(BaseModel):
    id: str
    name: str
    title: str
    intro: str
    round1: ChoiceBeat
    round2: dict[str, ChoiceBeat]
    round3: dict[str, ChoiceBeat] = Field(default_factory=dict)
    endingRules: list[EndingRule] = Field(default_factory=list)
    portrait: str = ""

    @model_validator(mode="after")
    def round_graph_complete(self) -> HistoryCharacter:
        expected = {"A", "B", "C"}
        if set(self.round2) != expected:
            raise ValueError(f"{self.id}: round2 必须恰好包含键 A/B/C")
        needed: set[str] = set()
        for beat in self.round2.values():
            for opt in beat.options:
                if not opt.node:
                    raise ValueError(f"{self.id}: round2 选项缺少 node")
                needed.add(opt.node)
        missing = sorted(needed - set(self.round3))
        if missing:
            raise ValueError(f"{self.id}: round3 缺少节点 {missing}")
        return self


class HistoryChoiceConfig(BaseModel):
    """对齐 frontend history-choice-data.js 的可渲染结构。"""

    title: str
    announcement: str
    characters: list[HistoryCharacter] = Field(min_length=1)
    globalEndings: dict[str, str] = Field(default_factory=dict)
    endingOrder: list[str] = Field(default_factory=list)
    assetsBase: str = ""
    teacherMode: bool = True
