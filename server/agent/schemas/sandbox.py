from __future__ import annotations

from pydantic import BaseModel, Field


class SandboxOption(BaseModel):
    key: str
    text: str
    cost: dict[str, int] = Field(default_factory=dict)
    effect: dict[str, int] = Field(default_factory=dict)
    narration: str = ""


class SandboxRound(BaseModel):
    id: str
    title: str
    situation: str
    options: list[SandboxOption] = Field(min_length=2, max_length=4)


class SandboxConfig(BaseModel):
    """长征沙盘：团队策略推演配置。"""

    id: str
    title: str
    theme: str
    intro: str
    initial_resources: dict[str, int] = Field(
        default_factory=lambda: {"粮食": 100, "士气": 80, "情报": 50}
    )
    win_condition: str = "在资源不归零的前提下抵达终点并完成思政小结"
    rounds: list[SandboxRound] = Field(min_length=1)
    ending_moral: str = ""
    unverified: bool = False
