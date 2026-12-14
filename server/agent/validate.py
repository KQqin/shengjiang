from __future__ import annotations

from typing import Any, TypeVar

from pydantic import BaseModel, ValidationError

from agent.schemas import SCHEMA_BY_TYPE, NodeType

T = TypeVar("T", bound=BaseModel)


def validate_model(model_cls: type[T], data: Any) -> tuple[T | None, list[str]]:
    try:
        return model_cls.model_validate(data), []
    except ValidationError as e:
        errors = [f"{'.'.join(str(x) for x in err['loc'])}: {err['msg']}" for err in e.errors()]
        return None, errors


def validate_node_payload(node_type: NodeType | str, data: Any) -> tuple[BaseModel | None, list[str]]:
    if isinstance(node_type, str):
        node_type = NodeType(node_type)
    if node_type == NodeType.HOME:
        return None, ["home 节点不走游戏 Skill 校验"]
    model_cls = SCHEMA_BY_TYPE.get(node_type)
    if model_cls is None:
        return None, [f"未知节点类型: {node_type}"]
    return validate_model(model_cls, data)
