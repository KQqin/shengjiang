from __future__ import annotations

import json
from typing import Any

from agent.llm import MOCK, chat_json, strict_json_schema
from agent.rag import format_context
from agent.course_retrieve import integrate_queries, retrieve_sizheng
from agent.schemas.common import (
    CanvasNode,
    CourseIntent,
    CourseOutline,
    NodeType,
    OutlineNodePlan,
)
from agent.skills import SKILL_BY_TYPE
from agent.skills.base import cards_blurb, read_prompt
from agent.store import confirm_draft, load_draft, new_id, save_draft
from agent.validate import validate_model, validate_node_payload


class MainAgent:
    """读入课件意图与节点列表，编排各 Skill，管理草案确认。"""

    async def outline(self, intent: CourseIntent, sizheng: str | None = None) -> CourseOutline:
        nodes = intent.nodes or [
            CanvasNode(id="home", type=NodeType.HOME, title="课件首页"),
            CanvasNode(id="n1", type=NodeType.HISTORY_CHOICE, title="历史抉择"),
        ]
        if MOCK:
            plans = [
                OutlineNodePlan(
                    node_id=n.id,
                    type=n.type,
                    role="首页导入" if n.type == NodeType.HOME else f"{n.type.value}互动环节",
                    summary=f"围绕「{intent.topic}」设计{n.title or n.type.value}节点",
                )
                for n in nodes
            ]
            return CourseOutline(
                topic=intent.topic,
                home_copy=f"本节课围绕「{intent.topic}」，通过互动组件引导学生参与思考。",
                learning_goals=intent.learning_goals or ["在参与中理解主题价值"],
                node_plans=plans,
                notes="MOCK 构思草案，须教师确认。",
                unverified=not bool(intent.cards),
            )

        system = read_prompt("system.txt") + "\n\n" + read_prompt("outline.txt")
        rag = format_context(intent.topic)
        if sizheng is None:
            sizheng = retrieve_sizheng(await integrate_queries(intent))
        user = (
            f"主题：{intent.topic}\n目标：{intent.learning_goals}\n"
            f"节点：{json.dumps([n.model_dump() for n in nodes], ensure_ascii=False)}\n"
            f"素材：\n{cards_blurb(intent.cards)}\n检索：\n{rag}\n"
            f"思政资料：\n{sizheng}\n"
        )
        raw = await chat_json(
            system=system,
            user=user,
            final=False,
            schema=strict_json_schema(CourseOutline),
            schema_name="course_outline",
        )
        model, errors = validate_model(CourseOutline, raw)
        if model is None:
            raise ValueError(f"构思方案校验失败: {errors}")
        return model

    async def generate(
        self,
        intent: CourseIntent,
        *,
        node_ids: list[str] | None = None,
        draft_id: str | None = None,
    ) -> dict[str, Any]:
        if not intent.nodes:
            intent.nodes = [
                CanvasNode(id="home", type=NodeType.HOME, title="课件首页"),
                CanvasNode(id="n1", type=NodeType.HISTORY_CHOICE, title="历史抉择"),
            ]
        sizheng = None
        if not MOCK:
            sizheng = retrieve_sizheng(await integrate_queries(intent))
        outline = await self.outline(intent, sizheng=sizheng)
        selected = intent.nodes
        if node_ids:
            selected = [n for n in intent.nodes if n.id in node_ids]
            if not selected:
                raise ValueError("指定的 node_ids 无匹配节点")

        configs: dict[str, Any] = {}
        errors: dict[str, list[str]] = {}
        for node in selected:
            if node.type == NodeType.HOME:
                configs[node.id] = {
                    "type": "home",
                    "title": intent.topic,
                    "description": outline.home_copy,
                }
                continue
            skill = SKILL_BY_TYPE.get(node.type)
            if skill is None:
                errors[node.id] = [f"无对应 Skill: {node.type}"]
                continue
            payload = await skill.generate(intent, node_params=node.params, sizheng=sizheng)
            model, verrs = validate_node_payload(node.type, payload)
            if model is None:
                errors[node.id] = verrs
            else:
                configs[node.id] = {"type": node.type.value, "config": model.model_dump()}

        draft_id = draft_id or new_id("draft")
        doc = {
            "id": draft_id,
            "status": "draft",
            "intent": intent.model_dump(),
            "sizheng": sizheng,
            "outline": outline.model_dump(),
            "nodes": configs,
            "errors": errors,
        }
        save_draft(draft_id, doc)
        return doc

    async def regenerate(self, draft_id: str, node_id: str) -> dict[str, Any]:
        doc = load_draft(draft_id)
        intent = CourseIntent.model_validate(doc["intent"])
        target = next((n for n in intent.nodes if n.id == node_id), None)
        if target is None:
            raise ValueError(f"草案中无节点 {node_id}")
        if target.type == NodeType.HOME:
            outline = CourseOutline.model_validate(doc["outline"])
            doc["nodes"][node_id] = {
                "type": "home",
                "title": intent.topic,
                "description": outline.home_copy,
            }
        else:
            skill = SKILL_BY_TYPE[target.type]
            payload = await skill.generate(
                intent,
                node_params=target.params,
                sizheng=doc.get("sizheng"),
            )
            model, verrs = validate_node_payload(target.type, payload)
            if model is None:
                doc.setdefault("errors", {})[node_id] = verrs
            else:
                doc.setdefault("nodes", {})[node_id] = {
                    "type": target.type.value,
                    "config": model.model_dump(),
                }
                if "errors" in doc and node_id in doc["errors"]:
                    del doc["errors"][node_id]
        doc["status"] = "draft"
        save_draft(draft_id, doc)
        return doc

    def confirm(self, draft_id: str) -> dict[str, Any]:
        path = confirm_draft(draft_id)
        data = load_draft(draft_id)
        data["final_path"] = str(path)
        return data

    def validate_payload(self, node_type: str, data: dict[str, Any]) -> dict[str, Any]:
        model, errors = validate_node_payload(node_type, data)
        return {
            "ok": model is not None,
            "errors": errors,
            "normalized": model.model_dump() if model else None,
        }
