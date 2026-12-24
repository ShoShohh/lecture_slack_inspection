"""Amazon Bedrock Runtime を OpenAI Chat Completions 風に薄く包む。

ViolationDetector は client.chat.completions.create(...) と api_key だけを使う。
Decisions API は使わない（経路 B: 通常呼び出しで JSON 判定）。
"""
from __future__ import annotations

import json
import os
import re
import time
from types import SimpleNamespace
from typing import Any, Optional

import boto3
from botocore.exceptions import ClientError


DEFAULT_BEDROCK_MODEL = "amazon.nova-lite-v1:0"
DEFAULT_BEDROCK_REGION = "ap-northeast-1"


def _region() -> str:
    return (
        os.environ.get("AWS_REGION")
        or os.environ.get("AWS_DEFAULT_REGION")
        or DEFAULT_BEDROCK_REGION
    )


def _model_id(explicit: Optional[str] = None) -> str:
    return (
        explicit
        or os.environ.get("BEDROCK_MODEL_ID")
        or os.environ.get("BEDROCK_MODEL")
        or DEFAULT_BEDROCK_MODEL
    )


def _schema_hint(response_format: Optional[dict]) -> str:
    if not response_format:
        return (
            "\n\nRespond with a single JSON object only. "
            "No markdown fences, no commentary."
        )
    rf_type = response_format.get("type")
    if rf_type == "json_schema":
        schema = (response_format.get("json_schema") or {}).get("schema") or {}
        return (
            "\n\nRespond with a single JSON object only that matches this JSON Schema. "
            "No markdown fences, no commentary.\n"
            f"{json.dumps(schema, ensure_ascii=False)}"
        )
    return (
        "\n\nRespond with a single JSON object only. "
        "No markdown fences, no commentary."
    )


def _to_converse_messages(messages: list[dict]) -> tuple[Optional[list], list]:
    system: list[dict] = []
    converse_msgs: list[dict] = []
    for m in messages:
        role = m.get("role") or "user"
        content = m.get("content") or ""
        if isinstance(content, list):
            text = "".join(
                part.get("text", "") if isinstance(part, dict) else str(part)
                for part in content
            )
        else:
            text = str(content)
        if role == "system":
            if text:
                system.append({"text": text})
            continue
        mapped = "assistant" if role == "assistant" else "user"
        converse_msgs.append({"role": mapped, "content": [{"text": text}]})
    return (system or None), converse_msgs


def _extract_json_text(raw: str) -> str:
    text = (raw or "").strip()
    if not text:
        return "{}"
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)
        text = text.strip()
    try:
        json.loads(text)
        return text
    except json.JSONDecodeError:
        pass
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:
        candidate = match.group(0)
        try:
            json.loads(candidate)
            return candidate
        except json.JSONDecodeError:
            pass
    return text


def _usage_from_converse(resp: dict) -> SimpleNamespace:
    usage = resp.get("usage") or {}
    prompt = int(usage.get("inputTokens") or 0)
    completion = int(usage.get("outputTokens") or 0)
    return SimpleNamespace(
        prompt_tokens=prompt,
        completion_tokens=completion,
        total_tokens=prompt + completion,
        prompt_tokens_details=SimpleNamespace(cached_tokens=0),
    )


def _content_from_converse(resp: dict) -> str:
    chunks: list[str] = []
    for msg in resp.get("output", {}).get("message", {}).get("content", []) or []:
        if isinstance(msg, dict) and "text" in msg:
            chunks.append(msg["text"])
    return "".join(chunks)


class _BedrockCompletions:
    def __init__(self, runtime_client):
        self._runtime = runtime_client

    def create(
        self,
        *,
        model: str,
        messages: list[dict],
        response_format: Optional[dict] = None,
        **_kwargs: Any,
    ):
        system, converse_msgs = _to_converse_messages(list(messages))
        if converse_msgs and converse_msgs[-1]["role"] == "user":
            hint = _schema_hint(response_format)
            last = converse_msgs[-1]["content"][0]["text"]
            converse_msgs[-1]["content"][0]["text"] = last + hint

        kwargs: dict[str, Any] = {
            "modelId": model,
            "messages": converse_msgs,
            "inferenceConfig": {"temperature": 0},
        }
        if system:
            kwargs["system"] = system

        # 講座アカウントの Bedrock はスロットリングしやすいので、評価用に短く再試行
        last_err: Exception | None = None
        resp = None
        for attempt in range(5):
            try:
                resp = self._runtime.converse(**kwargs)
                break
            except ClientError as e:
                last_err = e
                code = (e.response.get("Error") or {}).get("Code", "")
                if code not in {"ThrottlingException", "TooManyRequestsException"} or attempt == 4:
                    raise
                time.sleep(min(1.5 * (2 ** attempt), 12))
        if resp is None:
            raise last_err  # type: ignore[misc]
        raw = _content_from_converse(resp)
        content = _extract_json_text(raw) if response_format else raw
        return SimpleNamespace(
            choices=[SimpleNamespace(message=SimpleNamespace(content=content))],
            usage=_usage_from_converse(resp),
        )


class _BedrockChat:
    def __init__(self, runtime_client):
        self.completions = _BedrockCompletions(runtime_client)


class BedrockChatClient:
    """openai.OpenAI 互換のうち、ViolationDetector が使う部分だけを実装する。"""

    def __init__(self, runtime_client=None, region_name: Optional[str] = None):
        self.api_key = "bedrock"
        self._region = region_name or _region()
        self._runtime = runtime_client or boto3.client(
            "bedrock-runtime", region_name=self._region
        )
        self.chat = _BedrockChat(self._runtime)
        self.default_model = _model_id()


def create_bedrock_client(region_name: Optional[str] = None) -> BedrockChatClient:
    return BedrockChatClient(region_name=region_name)
