"""Command line entry: one prompt, or a session until you type exit."""

from __future__ import annotations

import argparse
import logging
import os
import sys
from pathlib import Path

from agent_from_scratch.loop import DEFAULT_MAX_STEPS, run_turn, system_prompt
from agent_from_scratch.tools import builtin_tools
from agent_from_scratch.xai import XaiConversation

_DEFAULT_MODEL = "grok-4.7"


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(
        prog="agent",
        description="Talk to a local tool-using agent backed by Grok.",
    )
    parser.add_argument(
        "prompt",
        nargs="*",
        help="Ask one question and exit. Omit this to start a session.",
    )
    parser.add_argument("--model", default=_DEFAULT_MODEL, help="Model id. Default: grok-4.7.")
    parser.add_argument(
        "--max-steps",
        type=int,
        default=DEFAULT_MAX_STEPS,
        help=f"Model calls allowed per user message. Default: {DEFAULT_MAX_STEPS}.",
    )
    parser.add_argument(
        "--root",
        default=".",
        help="Directory that file tools are allowed to touch. Default: current directory.",
    )
    args = parser.parse_args(argv)
    if args.max_steps < 1:
        raise SystemExit("--max-steps must be at least 1")

    _configure_logging()
    _load_dotenv(Path.cwd() / ".env")
    if not os.environ.get("XAI_API_KEY"):
        raise SystemExit(
            "XAI_API_KEY is not set. Copy .env.example to .env and add your key."
        )

    root = Path(args.root).resolve()
    try:
        registry = builtin_tools(root)
    except ValueError as err:
        raise SystemExit(str(err)) from err

    conversation = XaiConversation.create(
        registry,
        system_prompt(str(root)),
        model=args.model,
    )
    if args.prompt:
        question = " ".join(args.prompt)
        print(run_turn(conversation, registry, question, max_steps=args.max_steps))
        return
    _session(conversation, registry, args.max_steps)


def _session(conversation, registry, max_steps: int) -> None:
    print("Agent ready. Type exit to quit.")
    while True:
        try:
            text = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return
        if not text:
            continue
        if text.lower() in {"exit", "quit"}:
            return
        try:
            answer = run_turn(conversation, registry, text, max_steps=max_steps)
        except KeyboardInterrupt:
            print()
            return
        print(f"Agent: {answer}")


def _configure_logging() -> None:
    logging.basicConfig(level=logging.WARNING, format="%(message)s", stream=sys.stderr)
    logging.getLogger("agent_from_scratch").setLevel(logging.INFO)


def _load_dotenv(path: Path) -> None:
    if not path.is_file():
        return
    for raw_line in path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("export "):
            line = line[len("export ") :]
        if "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key:
            os.environ.setdefault(key, value)
