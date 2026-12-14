from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from agent.llm import MOCK, LLMError, chat_json, strict_json_schema
from agent.rag import format_context
from agent.course_retrieve import integrate_queries, retrieve_sizheng
from agent.schemas.common import CourseIntent, MaterialCard
from agent.store import load_golden
from agent.validate import validate_model

PROMPTS_DIR = Path(__file__).resolve().parents[1] / "prompts"


def read_prompt(name: str) -> str:
    return (PROMPTS_DIR / name).read_text(encoding="utf-8")


def cards_blurb(cards: list[MaterialCard]) -> str:
    if not cards:
        return "（无素材卡片，请审慎生成并标记待核验）"
    lines = []
    for c in cards:
        lines.append(
            f"- {c.title} | {c.kind} | 地点:{c.place} 人物:{c.people} 备注:{c.note} 标签:{','.join(c.tags)}"
        )
    return "\n".join(lines)


class BaseSkill:
    name: str = "base"
    golden_file: str = ""
    prompt_file: str = ""
    schema_cls: type

    async def generate(
        self,
        intent: CourseIntent,
        *,
        node_params: dict[str, Any] | None = None,
        sizheng: str | None = None,
    ) -> dict[str, Any]:
        node_params = node_params or {}
        if MOCK:
            data = self.mock_payload(intent, node_params)
            model, errors = validate_model(self.schema_cls, data)
            if model is None:
                raise LLMError(f"{self.name} MOCK 样例未通过校验: {errors}")
            return model.model_dump()

        system = read_prompt("system.txt") + "\n\n" + read_prompt(self.prompt_file)
        rag = format_context(intent.topic + " " + " ".join(intent.learning_goals))
        if sizheng is None:
            sizheng = retrieve_sizheng(await integrate_queries(intent))
        reference = f"思政资料：\n{sizheng}\n"
        user = self.build_user_prompt(intent, node_params, rag) + reference
        last_errors: list[str] = []
        for _ in range(3):
            data = await chat_json(
                system=system,
                user=user,
                final=False,
                schema=strict_json_schema(self.schema_cls),
                schema_name=f"{self.__class__.__name__.lower()}_content",
            )
            model, errors = validate_model(self.schema_cls, data)
            if model is not None:
                return model.model_dump()
            last_errors = errors
            user = (
                self.build_user_prompt(intent, node_params, rag)
                + reference
                + "\n\n上次 JSON 校验失败，请修正后仅输出完整 JSON：\n"
                + "\n".join(last_errors)
            )
        raise LLMError(f"{self.name} 生成失败，连续三次未通过 Schema 校验: {last_errors}")

    def mock_payload(self, intent: CourseIntent, node_params: dict[str, Any]) -> dict[str, Any]:
        data = load_golden(self.golden_file)
        return self.adapt_golden(data, intent, node_params)

    def adapt_golden(self, data: dict[str, Any], intent: CourseIntent, node_params: dict[str, Any]) -> dict[str, Any]:
        cloned = json.loads(json.dumps(data, ensure_ascii=False))
        if "title" in cloned and intent.topic:
            cloned["title"] = f"{intent.topic} · {self.name}"
        return cloned

    def build_user_prompt(self, intent: CourseIntent, node_params: dict[str, Any], rag: str) -> str:
        return (
            f"主题：{intent.topic}\n"
            f"学习目标：{intent.learning_goals}\n"
            f"节点参数：{json.dumps(node_params, ensure_ascii=False)}\n"
            f"素材卡片：\n{cards_blurb(intent.cards)}\n"
            f"补充：{intent.extra}\n"
            f"检索片段：\n{rag}\n"
        )
