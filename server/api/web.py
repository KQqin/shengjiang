from __future__ import annotations

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from agent.web_agent import WebAgent

router = APIRouter(prefix="/api/web", tags=["web-agent"])
agent = WebAgent()


class IngestBody(BaseModel):
    url: str
    max_pages: int = 40
    max_depth: int = 2


class RunBody(BaseModel):
    instruction: str = ""
    url: str | None = None
    max_pages: int = 40
    max_depth: int = 2


def _limits(max_pages: int, max_depth: int) -> None:
    if max_pages < 1 or max_pages > 40:
        raise HTTPException(status_code=400, detail="max_pages 必须在 1 到 40")
    if max_depth < 0 or max_depth > 2:
        raise HTTPException(status_code=400, detail="max_depth 必须在 0 到 2")


def _unavailable(exc: Exception) -> HTTPException:
    detail = str(exc) if "嵌入模型" in str(exc) else "思政资料库不可用"
    return HTTPException(status_code=503, detail=detail)


@router.get("/health")
def web_health():
    return agent.status()


@router.post("/ingest")
def ingest(body: IngestBody):
    _limits(body.max_pages, body.max_depth)
    try:
        return agent.ingest(body.url, max_pages=body.max_pages, max_depth=body.max_depth)
    except Exception as exc:
        raise _unavailable(exc) from exc


@router.get("/search")
def search(q: str):
    try:
        return agent.query(q)
    except Exception as exc:
        raise _unavailable(exc) from exc


@router.post("/run")
def run(body: RunBody):
    _limits(body.max_pages, body.max_depth)
    try:
        return agent.run(
            body.instruction,
            body.url,
            max_pages=body.max_pages,
            max_depth=body.max_depth,
        )
    except Exception as exc:
        raise _unavailable(exc) from exc
