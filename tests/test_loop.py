import json
from pathlib import Path

from agent_from_scratch.loop import ModelResponse, ToolCall, run_turn
from agent_from_scratch.tools import builtin_tools


class ScriptedConversation:
    def __init__(self, responses):
        self._responses = list(responses)
        self.events = []

    def add_user(self, text: str) -> None:
        self.events.append(("user", text))

    def sample(self) -> ModelResponse:
        return self._responses.pop(0)

    def add_response(self, response: ModelResponse) -> None:
        self.events.append(("assistant", response.content, [call.name for call in response.tool_calls]))

    def add_tool_result(self, result: str, tool_call_id: str) -> None:
        self.events.append(("tool", tool_call_id, result))


def test_loop_runs_a_tool_then_returns_the_answer(tmp_path):
    registry = builtin_tools(tmp_path)
    conversation = ScriptedConversation(
        [
            ModelResponse(
                content="",
                tool_calls=[
                    ToolCall(id="call-1", name="calculate", arguments='{"expression": "6 * 7"}')
                ],
            ),
            ModelResponse(content="42"),
        ]
    )
    answer = run_turn(conversation, registry, "What is 6 * 7?")
    assert answer == "42"
    tool_events = [event for event in conversation.events if event[0] == "tool"]
    assert json.loads(tool_events[0][2])["value"] == 42
    assert conversation.events[1][0] == "assistant"
    assert conversation.events[2][0] == "tool"


def test_loop_returns_text_when_no_tool_is_needed():
    registry = builtin_tools(Path("."))
    conversation = ScriptedConversation([ModelResponse(content="Hello")])
    assert run_turn(conversation, registry, "Hi") == "Hello"


def test_xai_adapter_imports():
    from agent_from_scratch.xai import XaiConversation

    assert callable(XaiConversation.create)


def test_loop_stops_at_the_step_limit(tmp_path):
    registry = builtin_tools(tmp_path)
    call = ToolCall(id="call-1", name="calculate", arguments='{"expression": "1 + 1"}')
    conversation = ScriptedConversation(
        [
            ModelResponse(content="", tool_calls=[call]),
            ModelResponse(content="", tool_calls=[call]),
        ]
    )
    answer = run_turn(conversation, registry, "Keep going", max_steps=2)
    assert answer == "Stopped after 2 model calls without a final answer."
    assert len([event for event in conversation.events if event[0] == "tool"]) == 2
