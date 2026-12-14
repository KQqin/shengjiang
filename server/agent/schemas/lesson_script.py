from __future__ import annotations

from pydantic import BaseModel, Field


class LessonSection(BaseModel):
    heading: str
    body: str = Field(description="可直接口述的讲稿正文")
    board: str = Field(default="", description="板书/大屏要点，短句")


class LessonScriptConfig(BaseModel):
    """主题讲稿：开场、分段正文、板书要点与收束。"""

    title: str
    opening: str
    sections: list[LessonSection] = Field(min_length=3, max_length=5)
    closing: str
    discussion_prompts: list[str] = Field(default_factory=list, max_length=5)
    unverified: bool = False
