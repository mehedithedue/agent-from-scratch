"""Local tools the agent can call. Nothing here talks to the model."""

from __future__ import annotations

import ast
import json
import operator
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path

MAX_EXPRESSION_LENGTH = 200
MAX_EXPONENT = 20
MAX_FILE_CHARS = 20_000

_BINOPS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
_UNARY = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}


@dataclass(frozen=True)
class ToolSpec:
    name: str
    description: str
    parameters: dict
    handler: Callable[..., object]


class ToolRegistry:
    """Name-to-handler map. `invoke` always returns a string for the model."""

    def __init__(self, specs: list[ToolSpec]) -> None:
        names = [spec.name for spec in specs]
        if len(names) != len(set(names)):
            raise ValueError("Tool names must be unique")
        self._specs = list(specs)
        self._by_name = {spec.name: spec for spec in specs}

    @property
    def specs(self) -> list[ToolSpec]:
        return list(self._specs)

    def invoke(self, name: str, arguments: str) -> str:
        spec = self._by_name.get(name)
        if spec is None:
            return json.dumps({"error": f"Unknown tool: {name}"})
        try:
            payload = json.loads(arguments) if arguments else {}
        except json.JSONDecodeError as err:
            return json.dumps({"error": f"Invalid arguments: {err}"})
        if not isinstance(payload, dict):
            return json.dumps({"error": "Arguments must be a JSON object"})
        try:
            result = spec.handler(**payload)
        except Exception as err:
            return json.dumps({"error": f"{type(err).__name__}: {err}"})
        if isinstance(result, str):
            return result
        return json.dumps(result)


def builtin_tools(root: Path) -> ToolRegistry:
    """Calculator plus file tools confined to `root`."""
    root = root.resolve()
    if not root.is_dir():
        raise ValueError(f"Root is not a directory: {root}")
    return ToolRegistry(
        [
            ToolSpec(
                name="calculate",
                description=(
                    "Evaluate an arithmetic expression. "
                    "Allowed: numbers and + - * / // % ** and parentheses."
                ),
                parameters={
                    "type": "object",
                    "properties": {
                        "expression": {
                            "type": "string",
                            "description": "Expression to evaluate, such as (2 + 3) * 4.",
                        }
                    },
                    "required": ["expression"],
                    "additionalProperties": False,
                },
                handler=calculate,
            ),
            ToolSpec(
                name="list_directory",
                description="List files and folders in one directory inside the working root.",
                parameters={
                    "type": "object",
                    "properties": {
                        "path": {
                            "type": "string",
                            "description": "Directory path relative to the working root. Use . for the root.",
                        }
                    },
                    "required": ["path"],
                    "additionalProperties": False,
                },
                handler=lambda path: list_directory(root, path),
            ),
            ToolSpec(
                name="read_file",
                description="Read a UTF-8 text file inside the working root.",
                parameters={
                    "type": "object",
                    "properties": {
                        "path": {
                            "type": "string",
                            "description": "File path relative to the working root.",
                        }
                    },
                    "required": ["path"],
                    "additionalProperties": False,
                },
                handler=lambda path: read_file(root, path),
            ),
        ]
    )


def calculate(expression: str) -> dict:
    if len(expression) > MAX_EXPRESSION_LENGTH:
        raise ValueError(f"Expression longer than {MAX_EXPRESSION_LENGTH} characters")
    tree = ast.parse(expression, mode="eval")
    value = _eval_expr(tree.body)
    return {"expression": expression, "value": value}


def list_directory(root: Path, path: str) -> dict:
    directory = _inside_root(root, path)
    if not directory.is_dir():
        raise ValueError(f"Not a directory: {path}")
    entries = []
    for child in sorted(directory.iterdir(), key=lambda item: item.name):
        kind = "dir" if child.is_dir() else "file"
        entries.append({"name": child.name, "kind": kind})
    return {"path": path, "entries": entries}


def read_file(root: Path, path: str) -> dict:
    file_path = _inside_root(root, path)
    if not file_path.is_file():
        raise ValueError(f"Not a file: {path}")
    try:
        text = file_path.read_text(encoding="utf-8")
    except UnicodeDecodeError as err:
        raise ValueError(f"File is not UTF-8 text: {path}") from err
    truncated = len(text) > MAX_FILE_CHARS
    if truncated:
        text = text[:MAX_FILE_CHARS]
    return {"path": path, "content": text, "truncated": truncated}


def _inside_root(root: Path, raw: str) -> Path:
    root_resolved = root.resolve()
    candidate = Path(raw)
    if not candidate.is_absolute():
        candidate = root_resolved / candidate
    resolved = candidate.resolve()
    if resolved != root_resolved and root_resolved not in resolved.parents:
        raise ValueError(f"Path is outside the working root: {raw}")
    return resolved


def _eval_expr(node: ast.AST) -> int | float:
    if isinstance(node, ast.Constant) and type(node.value) in (int, float):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _BINOPS:
        left = _eval_expr(node.left)
        right = _eval_expr(node.right)
        if isinstance(node.op, ast.Pow):
            if type(right) is not int or right < 0 or right > MAX_EXPONENT:
                raise ValueError(f"Exponent must be an integer from 0 to {MAX_EXPONENT}")
        return _BINOPS[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp) and type(node.op) in _UNARY:
        return _UNARY[type(node.op)](_eval_expr(node.operand))
    raise ValueError("Only numbers and + - * / // % ** are allowed")
