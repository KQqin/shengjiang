from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from agent.llm import health_info
from agent.main_agent import MainAgent
from agent.schemas.common import CanvasNode, CourseIntent, MaterialCard, NodeType
from agent.skills import SKILL_BY_TYPE

router = APIRouter(prefix="/api/agent", tags=["agent"])
agent = MainAgent()


class IntentBody(BaseModel):
    topic: str
    learning_goals: list[str] = Field(default_factory=list)
    cards: list[MaterialCard] = Field(default_factory=list)
    nodes: list[CanvasNode] = Field(default_factory=list)
    extra: str = ""


class GenerateBody(IntentBody):
    node_ids: list[str] | None = None
    draft_id: str | None = None


class RegenerateBody(BaseModel):
    draft_id: str
    node_id: str


class ConfirmBody(BaseModel):
    draft_id: str


class ValidateBody(BaseModel):
    type: NodeType
    config: dict[str, Any]


@router.get("/health")
def agent_health():
    return {
        "status": "ok",
        "skills": [t.value for t in SKILL_BY_TYPE],
        "llm": health_info(),
    }


@router.post("/outline")
async def outline(body: IntentBody):
    intent = CourseIntent.model_validate(body.model_dump())
    result = await agent.outline(intent)
    return result.model_dump()


@router.post("/generate")
async def generate(body: GenerateBody):
    intent = CourseIntent.model_validate(
        body.model_dump(exclude={"node_ids", "draft_id"})
    )
    try:
        return await agent.generate(intent, node_ids=body.node_ids, draft_id=body.draft_id)
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@router.post("/regenerate")
async def regenerate(body: RegenerateBody):
    try:
        return await agent.regenerate(body.draft_id, body.node_id)
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e)) from e


@router.post("/confirm")
def confirm(body: ConfirmBody):
    try:
        return agent.confirm(body.draft_id)
    except FileNotFoundError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e


@router.post("/validate")
def validate(body: ValidateBody):
    return agent.validate_payload(body.type.value, body.config)
