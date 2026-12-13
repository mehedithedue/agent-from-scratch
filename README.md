# agent-from-scratch

An LLM agent loop written in plain Python, with no framework, so the control flow stays in one file.

![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776AB)

## Why this exists

I am Mehedi Hasan, a backend engineer. For eight years I have shipped PHP/Laravel, Node.js/TypeScript, Python, and Java. One of those systems was a production text-to-SQL assistant on Claude and Gemini, with tool calling, schema retrieval, SQL guardrails, prompt caching, and audit and cost tracking. This repo is where I rebuild that kind of agent from the loop up. LangChain is not a dependency. The work is staged: this loop first, then tests, an API, cost logs, and evals over the next few weeks.

## How it works

The model does not run tools. It returns tool calls. `run_turn` in `loop.py` runs each client-side call and sends the result back with that call's id. The next model request includes the result. The turn ends when a response has no client-side tool calls, and the loop returns the response text.

On the Claude Messages API the same idea is a `tool_use` block, a `tool_result` carrying `tool_use_id`, and a stop when `stop_reason == "end_turn"`. That client is stage 1. It is not in this tree. The code that runs today calls Grok through the xAI SDK (`xai.py`). `XaiConversation.sample` keeps calls whose type is `client_side_tool`, and `add_tool_result` sends `tool_result(..., tool_call_id=...)`.

```mermaid
sequenceDiagram
    participant User
    participant Loop as Agent loop
    participant API as xAI API
    participant Tool
    User->>Loop: question
    Loop->>API: messages and tool schemas
    API-->>Loop: tool call with id
    Loop->>Tool: run the named function
    Tool-->>Loop: result string
    Loop->>API: tool_result for that id
    API-->>Loop: text, no tool calls
    Loop-->>User: answer
```

If the model is still requesting tools after `max_steps` calls (default 8), the loop returns `Stopped after N model calls without a final answer.`

## Current status

The loop works against `grok-4.7`. Tools are `calculate`, `list_directory`, and `read_file`. `calculate` evaluates arithmetic by walking an `ast` tree. The file tools resolve paths and refuse anything outside `--root`. `read_file` returns at most 20,000 characters and sets `truncated` when it cuts the file. Unknown tools, bad JSON, and exceptions from a handler come back as JSON `{"error": "..."}`, not as an `is_error` flag. There is no `get_time` tool, no per-tool timeout, and no dump of the raw HTTP request. `pytest` covers the calculator, the path check, and the loop with a scripted conversation. Those tests do not call the API.

Stages 1 and 2 are in progress. Stages 3 through 8 are planned.

## Quickstart

Python 3.10 or newer.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
```

Put an xAI API key in `.env` as `XAI_API_KEY`. How to create one is on the [xAI docs](https://docs.x.ai). `.env` is gitignored. The loader does not override a key already set in the environment.

```bash
python -m agent_from_scratch "What is (2 + 3) * 4?"
```

Omit the question to open a session. `exit` or `quit` ends it. `--model` defaults to `grok-4.7`, `--max-steps` to 8, and `--root` to the current directory. After install, the `agent` command calls the same entry point.

Tool calls are logged to stderr. When `calculate` runs, the lines follow this format from `loop.py` (arguments and results are previewed at 200 characters):

```text
tool calculate({"expression": "(2 + 3) * 4"})
tool calculate -> {"expression": "(2 + 3) * 4", "value": 20}
step 1/8 called 1 tool(s)
```

The model's own text is printed on stdout. I have not pasted a live run here.

<!-- paste real trace output here -->

Tests, no API key required:

```bash
pytest
```

## Design decisions

### No framework

`run_turn` is the policy: append the user message, call the model, run tools, stop. `xai.py` only adapts the xAI SDK to four methods (`add_user`, `sample`, `add_response`, `add_tool_result`). A different provider is another class with those methods. The tests use that seam.

### Arithmetic stays in ast

`calculate` calls `ast.parse(expression, mode="eval")` and walks the tree in `_eval_expr`. Allowed nodes are number constants, `+ - * / // % **`, and unary plus and minus. Names, attribute access, and function calls raise `ValueError`. Exponents must be integers from 0 to 20. Expressions longer than 200 characters are rejected. `mode="eval"` is the parser mode for an expression. The tool never calls the `eval` builtin. The limits live in `_eval_expr`, so the system prompt cannot turn them off.

### Step cap

Each user message gets at most `max_steps` model calls, 8 unless you pass `--max-steps`. The CLI rejects a value below 1. When the cap is hit mid-tool-use, the function returns a sentence instead of calling the model again.

### Tool errors go back to the model

`ToolRegistry.invoke` catches an unknown name, invalid JSON, a non-object payload, and any exception from the handler. It returns a JSON string `{"error": "..."}`. The loop appends that string as the tool result, then calls the model again. Division by zero is one of the cases `tests/test_tools.py` checks. An `is_error: true` field is stage 2. It is not in this code.

### Paths stay inside the root

`list_directory` and `read_file` resolve the path and require it to be the root or a child of the root. A `..` segment that lands outside returns `{"error": "ValueError: Path is outside the working root: ..."}`. Symlinks are resolved before that check.

## Roadmap

The rows are the plan. Status is what the tree contains today.

| Stage | What it adds | Skills shown | Status |
| --- | --- | --- | --- |
| 1. Raw tool-use loop | Claude Messages API directly, tools `get_time(tz)` and `calc(expr)` (ast-based), printed trace of every step | Direct Messages API, tool schemas, a step-by-step trace | 🚧 in progress |
| 2. Hardening | `max_steps` cap, timeouts, tool errors returned as `is_error` so the model recovers | Bounded loops, timeouts, recoverable tool errors | 🚧 in progress |
| 3. Structured output | Validated Pydantic `Answer{answer, confidence, sources[], needs_clarification}`, one retry with the validation error, pytest with a mocked client | Schema validation, a single retry, tests that do not call a model | ⬜ planned |
| 4. Agent as an API | FastAPI `POST /ask`, `GET /health`, async client, dependency-injected LLM client, settings from env, tests with a fake LLM. `POST /ask/stream` with Server-Sent Events for tokens and tool-call events. CI with GitHub Actions | HTTP API, streaming, injection, CI | ⬜ planned |
| 5. Cost, tokens, and caching | Per-request JSONL log (input and output tokens, cache read and write, latency, tool calls, cost in USD), prompt caching on the system prompt and tool definitions, a before/after table, a p50/p95 latency script | Token accounting, prompt caching, latency percentiles | ⬜ planned |
| 6. MCP client | Connects to a separate `sql-guard-mcp` server (read-only Postgres, SELECT-only role, parser guard, row cap, timeout), discovers tools dynamically, converts them to Claude tool schemas, answers questions over the Chinook sample database. Prompt-injection tests that the agent cannot cause a write | MCP, dynamic tool schemas, read-only SQL, injection tests | ⬜ planned |
| 7. Evals | Golden set of Chinook questions with expected result sets, including hard joins and must-refuse cases. Execution accuracy by comparing result sets, plus tool calls, tokens, latency, and cost, across 2 models and 3 runs | Result-set scoring, multi-model evals | ⬜ planned |
| 8. Framework comparison | The same agent rebuilt in LangGraph in a separate repo, with Langfuse tracing, measured against this loop on the same eval set, plus a write-up of what the framework provides and what it hides | LangGraph, tracing, a measured comparison | ⬜ planned |

Stage 1 is in progress because the loop, an ast calculator, and stderr lines for each tool call exist. The Claude Messages API, `get_time`, and a full printed trace do not. Stage 2 is in progress because `max_steps` exists. Timeouts and `is_error` do not. The pytest suite is for the current loop and tools. The mocked-client tests in stage 3 are still planned.

## Results

No measurements yet. Each cell is a placeholder until stages 5 and 7 record real runs.

### Caching

| | Input tokens | Output tokens | Cache read tokens | Cache write tokens | Latency p50 | Latency p95 | Cost USD |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Before caching | TBD (Stage 5) | TBD (Stage 5) | TBD (Stage 5) | TBD (Stage 5) | TBD (Stage 5) | TBD (Stage 5) | TBD (Stage 5) |
| After caching | TBD (Stage 5) | TBD (Stage 5) | TBD (Stage 5) | TBD (Stage 5) | TBD (Stage 5) | TBD (Stage 5) | TBD (Stage 5) |

### Eval accuracy

Two models, three runs each. Model ids are not chosen yet.

| | Execution accuracy | Tool calls | Tokens | Latency | Cost USD |
| --- | --- | --- | --- | --- | --- |
| Model 1, run 1 | TBD (Stage 7) | TBD (Stage 7) | TBD (Stage 7) | TBD (Stage 7) | TBD (Stage 7) |
| Model 1, run 2 | TBD (Stage 7) | TBD (Stage 7) | TBD (Stage 7) | TBD (Stage 7) | TBD (Stage 7) |
| Model 1, run 3 | TBD (Stage 7) | TBD (Stage 7) | TBD (Stage 7) | TBD (Stage 7) | TBD (Stage 7) |
| Model 2, run 1 | TBD (Stage 7) | TBD (Stage 7) | TBD (Stage 7) | TBD (Stage 7) | TBD (Stage 7) |
| Model 2, run 2 | TBD (Stage 7) | TBD (Stage 7) | TBD (Stage 7) | TBD (Stage 7) | TBD (Stage 7) |
| Model 2, run 3 | TBD (Stage 7) | TBD (Stage 7) | TBD (Stage 7) | TBD (Stage 7) | TBD (Stage 7) |

## Project structure

```text
.
├── .env.example
├── .gitignore
├── pyproject.toml
├── README.md
├── src/
│   └── agent_from_scratch/
│       ├── __init__.py
│       ├── __main__.py
│       ├── cli.py
│       ├── loop.py
│       ├── tools.py
│       └── xai.py
└── tests/
    ├── test_loop.py
    └── test_tools.py
```

## What I learned

<!-- Mehedi: edit in your own words -->

- I send the tool call id back with the result. Without that id, two calls in one turn would be easy to mix up.
- I parse `calculate` with `ast` and walk the tree myself. A name or a function call is an error, not something the prompt has to forbid.
- I cap each user message at 8 model calls. Past that, the loop returns a sentence and stops.
- I return tool failures as JSON `{"error": ...}` so the next model call can read them. `is_error` is not in this code.
- I test the loop with a scripted conversation, so `pytest` does not need `XAI_API_KEY`.

## Related repos

These are not on github.com/mehedithedue yet. No links until they are.

- `sql-guard-mcp`, coming soon
- `rag-lab`, coming soon
- `text2sql-graph`, coming soon
- `spring-agent-api`, coming soon

## License

There is no `LICENSE` file. Add one before this repo is public.
