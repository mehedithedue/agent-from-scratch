"""The agent loop. It owns when to call tools and when to stop."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Protocol

from agent_from_scratch.tools import ToolRegistry

logger = logging.getLogger(__name__)

DEFAULT_MAX_STEPS = 8
PREVIEW_CHARS = 200


class Conversation(Protocol):
    def add_user(self, text: str) -> None:
        """Append a user message."""

    def sample(self) -> ModelResponse:
        """Ask the model for the next response."""

    def add_response(self, response: ModelResponse) -> None:
        """Append the model's response so the next turn can see it."""

    def add_tool_result(self, result: str, tool_call_id: str) -> None:
        """Append the output of one client-side tool call."""


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: str


@dataclass
class ModelResponse:
    content: str
    tool_calls: list[ToolCall] = field(default_factory=list)
    raw: object | None = None


def run_turn(
    conversation: Conversation,
    registry: ToolRegistry,
    user_text: str,
    *,
    max_steps: int = DEFAULT_MAX_STEPS,
) -> str:
    """Send one user message and run tools until the model answers or the cap hits."""
    if max_steps < 1:
        raise ValueError("max_steps must be at least 1")
    conversation.add_user(user_text)
    for step in range(1, max_steps + 1):
        response = conversation.sample()
        conversation.add_response(response)
        if not response.tool_calls:
            return response.content
        for call in response.tool_calls:
            result = registry.invoke(call.name, call.arguments)
            logger.info("tool %s(%s)", call.name, _preview(call.arguments))
            logger.info("tool %s -> %s", call.name, _preview(result))
            conversation.add_tool_result(result, call.id)
        logger.info("step %s/%s called %s tool(s)", step, max_steps, len(response.tool_calls))
    return f"Stopped after {max_steps} model calls without a final answer."


def system_prompt(root: str) -> str:
    return (
        "You are a local assistant with tools. "
        "Call a tool when it can answer the question, then answer from its result. "
        "If a tool returns an error, explain the error in plain text. "
        f"File tools are confined to this directory: {root}"
    )


def _preview(text: str) -> str:
    if len(text) <= PREVIEW_CHARS:
        return text
    return text[:PREVIEW_CHARS] + "..."
