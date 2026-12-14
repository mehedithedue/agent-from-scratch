import json
from pathlib import Path

import pytest

from agent_from_scratch.tools import ToolRegistry, ToolSpec, builtin_tools, calculate


def test_calculate_arithmetic():
    assert calculate("(2 + 3) * 4")["value"] == 20
    assert calculate("7 // 2")["value"] == 3


def test_calculate_rejects_names_and_large_exponents():
    with pytest.raises(ValueError):
        calculate("__import__('os')")
    with pytest.raises(ValueError):
        calculate("2 ** 100")
    with pytest.raises(ValueError):
        calculate("True")


def test_unknown_tool_and_bad_json_return_errors():
    registry = ToolRegistry(
        [
            ToolSpec(
                name="echo",
                description="Echo text.",
                parameters={"type": "object", "properties": {}},
                handler=lambda text: {"text": text},
            )
        ]
    )
    missing = json.loads(registry.invoke("nope", "{}"))
    assert "Unknown tool" in missing["error"]
    invalid = json.loads(registry.invoke("echo", "{"))
    assert "Invalid arguments" in invalid["error"]


def test_handler_exception_is_returned_to_the_model():
    registry = builtin_tools(Path("."))
    payload = json.loads(registry.invoke("calculate", json.dumps({"expression": "1 / 0"})))
    assert "ZeroDivisionError" in payload["error"]


def test_file_tools_stay_inside_the_root(tmp_path: Path):
    (tmp_path / "notes.txt").write_text("hello", encoding="utf-8")
    outside = tmp_path.parent / "agent-from-scratch-secret.txt"
    outside.write_text("nope", encoding="utf-8")
    registry = builtin_tools(tmp_path)
    try:
        listed = json.loads(registry.invoke("list_directory", json.dumps({"path": "."})))
        assert {"name": "notes.txt", "kind": "file"} in listed["entries"]

        read = json.loads(registry.invoke("read_file", json.dumps({"path": "notes.txt"})))
        assert read["content"] == "hello"
        assert read["truncated"] is False

        escaped = json.loads(
            registry.invoke(
                "read_file",
                json.dumps({"path": "../agent-from-scratch-secret.txt"}),
            )
        )
        assert "outside the working root" in escaped["error"]
    finally:
        outside.unlink(missing_ok=True)


def test_read_file_truncates(tmp_path: Path):
    (tmp_path / "big.txt").write_text("x" * 20_001, encoding="utf-8")
    registry = builtin_tools(tmp_path)
    read = json.loads(registry.invoke("read_file", json.dumps({"path": "big.txt"})))
    assert read["truncated"] is True
    assert len(read["content"]) == 20_000
