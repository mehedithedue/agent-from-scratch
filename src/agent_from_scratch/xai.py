"""xAI SDK adapter. The loop never imports this module."""

from __future__ import annotations

import os

from xai_sdk import Client
from xai_sdk.chat import system, tool, tool_result, user
from xai_sdk.tools import get_tool_call_type

from agent_from_scratch.loop import ModelResponse, ToolCall
from agent_from_scratch.tools import ToolRegistry

_CLIENT_SIDE = "client_side_tool"
_DEFAULT_MODEL = "grok-4.7"


class XaiConversation:
    """Keeps one xAI chat and exposes the Conversation methods the loop expects."""

    def __init__(self, chat) -> None:
        self._chat = chat

    @classmethod
    def create(
        cls,
        registry: ToolRegistry,
        system_text: str,
        *,
        model: str = _DEFAULT_MODEL,
        api_key: str | None = None,
    ) -> XaiConversation:
        key = api_key if api_key is not None else os.environ.get("XAI_API_KEY")
        client = Client(api_key=key)
        chat = client.chat.create(
            model=model,
            tools=_sdk_tools(registry),
            messages=[system(system_text)],
        )
        return cls(chat)

    def add_user(self, text: str) -> None:
        self._chat.append(user(text))

    def sample(self) -> ModelResponse:
        raw = self._chat.sample()
        return ModelResponse(
            content=raw.content or "",
            tool_calls=_client_tool_calls(raw),
            raw=raw,
        )

    def add_response(self, response: ModelResponse) -> None:
        if response.raw is None:
            raise ValueError("XaiConversation requires the raw SDK response")
        self._chat.append(response.raw)

    def add_tool_result(self, result: str, tool_call_id: str) -> None:
        self._chat.append(tool_result(result, tool_call_id=tool_call_id))


def _sdk_tools(registry: ToolRegistry):
    return [
        tool(
            name=spec.name,
            description=spec.description,
            parameters=spec.parameters,
        )
        for spec in registry.specs
    ]


def _client_tool_calls(raw) -> list[ToolCall]:
    calls = []
    for tool_call in getattr(raw, "tool_calls", None) or []:
        if get_tool_call_type(tool_call) != _CLIENT_SIDE:
            continue
        calls.append(
            ToolCall(
                id=tool_call.id,
                name=tool_call.function.name,
                arguments=tool_call.function.arguments,
            )
        )
    return calls
