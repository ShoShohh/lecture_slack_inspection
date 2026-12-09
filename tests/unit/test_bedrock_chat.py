"""Bedrock 経路（経路 B）の単体テスト。API 実呼びはしない。"""
from __future__ import annotations

import json
from unittest.mock import MagicMock

from common.bedrock_chat import (
    BedrockChatClient,
    _extract_json_text,
    _schema_hint,
    create_bedrock_client,
)


def test_extract_json_text_strips_fence():
    assert _extract_json_text('```json\n{"decision":"safe"}\n```') == '{"decision":"safe"}'


def test_schema_hint_includes_json_schema():
    rf = {
        "type": "json_schema",
        "json_schema": {
            "name": "x",
            "schema": {"type": "object", "properties": {"decision": {"type": "string"}}},
        },
    }
    hint = _schema_hint(rf)
    assert "JSON Schema" in hint
    assert "decision" in hint


def test_bedrock_completions_create_parses_converse():
    runtime = MagicMock()
    runtime.converse.return_value = {
        "output": {
            "message": {
                "content": [
                    {
                        "text": '```json\n{"decision":"warn","candidates":["11-xiii"],"reason":"invite"}\n```'
                    }
                ]
            }
        },
        "usage": {"inputTokens": 12, "outputTokens": 34},
    }
    client = BedrockChatClient(runtime_client=runtime)
    resp = client.chat.completions.create(
        model="amazon.nova-lite-v1:0",
        messages=[{"role": "user", "content": "hello"}],
        response_format={"type": "json_object"},
    )
    assert json.loads(resp.choices[0].message.content)["decision"] == "warn"
    assert resp.usage.prompt_tokens == 12
    assert resp.usage.completion_tokens == 34
    runtime.converse.assert_called_once()
    kwargs = runtime.converse.call_args.kwargs
    assert kwargs["modelId"] == "amazon.nova-lite-v1:0"
    assert "JSON" in kwargs["messages"][-1]["content"][0]["text"]


def test_create_bedrock_client_uses_injected_runtime(mocker):
    runtime = MagicMock()
    mocker.patch("common.bedrock_chat.boto3.client", return_value=runtime)
    client = create_bedrock_client(region_name="ap-northeast-1")
    assert client.api_key == "bedrock"
    assert client.chat.completions._runtime is runtime
