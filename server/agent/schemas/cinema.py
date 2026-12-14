from __future__ import annotations

from pydantic import BaseModel, Field


class CinemaChoice(BaseModel):
    key: str
    text: str
    next_scene_id: str
    reflection: str = ""


class CinemaScene(BaseModel):
    id: str
    title: str
    narration: str
    visual_hint: str = ""
    choices: list[CinemaChoice] = Field(default_factory=list)
    is_ending: bool = False
    ending_moral: str = ""


class CinemaConfig(BaseModel):
    """时空影院：分支剧情体验配置。"""

    id: str
    title: str
    theme: str
    intro: str
    start_scene_id: str
    scenes: list[CinemaScene] = Field(min_length=1)
    unverified: bool = False
