from __future__ import annotations

import json
import os
import re
from typing import Any

import httpx

import config  # noqa: F401  # 加载仓库 .env

MOCK = os.getenv("AGENT_MOCK", os.getenv("MOCK", "1")) == "1"
LLM_BASE_URL = os.getenv(
    "LLM_BASE_URL",
    os.getenv("OPENAI_BASE_URL", "https://dashscope.aliyuncs.com/compatible-mode/v1"),
).rstrip("/")
LLM_API_KEY = os.getenv("LLM_API_KEY", os.getenv("OPENAI_API_KEY", ""))
MODEL_DRAFT = os.getenv("AGENT_MODEL_DRAFT", os.getenv("MODEL", "qwen4-max"))
MODEL_FINAL = os.getenv("AGENT_MODEL_FINAL", MODEL_DRAFT)
MAX_TOKENS = int(os.getenv("LLM_MAX_TOKENS", "12000"))
TRUST_ENV = os.getenv("LLM_TRUST_ENV", "0") == "1"


class LLMError(RuntimeError):
    pass


def strict_json_schema(model_cls: type[Any]) -> dict[str, Any]:
    """将 Pydantic Schema 调整为兼容严格 JSON Schema 输出的形状。"""
    schema = model_cls.model_json_schema()

    def visit(node: Any) -> None:
        if not isinstance(node, dict):
            return
        for defs_key in ("$defs", "definitions"):
            defs = node.get(defs_key)
            if isinstance(defs, dict):
                for child in defs.values():
                    visit(child)
        properties = node.get("properties")
        if isinstance(properties, dict):
            node["additionalProperties"] = False
            node["required"] = list(properties)
            for child in properties.values():
                visit(child)
        for key in ("items", "additionalProperties", "anyOf", "oneOf", "allOf"):
            value = node.get(key)
            if isinstance(value, dict):
                visit(value)
            elif isinstance(value, list):
                for item in value:
                    visit(item)

    visit(schema)
    return schema


def _extract_json(text: str) -> Any:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        m = re.search(r"\{[\s\S]*\}|\[[\s\S]*\]", text)
        if not m:
            raise LLMError("模型输出中未找到 JSON")
        return json.loads(m.group(0))


async def chat_json(
    *,
    system: str,
    user: str,
    final: bool = False,
    temperature: float = 0.4,
    schema: dict[str, Any] | None = None,
    schema_name: str = "course_content",
) -> Any:
    """调用 OpenAI 兼容接口，返回解析后的 JSON。调用方负责 MOCK 短路。"""
    if not LLM_API_KEY:
        raise LLMError("未配置 LLM_API_KEY（或兼容旧配置的 OPENAI_API_KEY）")

    model = MODEL_FINAL if final else MODEL_DRAFT
    headers = {
        "Authorization": f"Bearer {LLM_API_KEY}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "temperature": temperature,
        "max_tokens": MAX_TOKENS,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    }
    if schema:
        payload["response_format"] = {
            "type": "json_schema",
            "json_schema": {
                "name": schema_name,
                "strict": True,
                "schema": schema,
            },
        }
    else:
        payload["response_format"] = {"type": "json_object"}
    url = f"{LLM_BASE_URL}/chat/completions"
    # 默认绕过本机系统代理。需要代理时显式设置 LLM_TRUST_ENV=1。
    async with httpx.AsyncClient(timeout=120.0, trust_env=TRUST_ENV) as client:
        resp = await client.post(url, headers=headers, json=payload)
        if resp.status_code >= 400:
            raise LLMError(f"LLM HTTP {resp.status_code}: {resp.text[:400]}")
        data = resp.json()
    try:
        choice = data["choices"][0]
        content = choice.get("message", {}).get("content")
        finish_reason = choice.get("finish_reason")
    except (KeyError, IndexError, TypeError) as e:
        raise LLMError(f"LLM 响应结构异常: {data!r}") from e
    if not isinstance(content, str) or not content.strip():
        raise LLMError(f"LLM 返回空内容 (finish_reason={finish_reason})")
    try:
        return _extract_json(content)
    except (json.JSONDecodeError, LLMError) as e:
        if finish_reason == "length":
            raise LLMError(f"LLM 输出被截断 (finish_reason=length): {e}") from e
        if isinstance(e, LLMError):
            raise
        raise LLMError(f"模型输出 JSON 解析失败: {e}") from e


def health_info() -> dict[str, Any]:
    return {
        "mock": MOCK,
        "has_api_key": bool(LLM_API_KEY),
        "base_url": LLM_BASE_URL,
        "model_draft": MODEL_DRAFT,
        "model_final": MODEL_FINAL,
        "max_tokens": MAX_TOKENS,
        "trust_env": TRUST_ENV,
        "structured_output": "json_schema",
    }
