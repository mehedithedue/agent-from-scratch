# agent-from-scratch

An LLM agent loop written in plain Python, with no framework, so the control flow stays in one file.

![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776AB)

## Why this exists

A question that becomes a SQL statement needs a harness around the model. The schema has to be retrieved, the statement has to stay inside a read-only role, the stable prompt prefix should be cacheable, and the call should leave a trace with a cost. This repository is that harness, built from the loop up. Dependencies are the xAI SDK and pytest. The loop is in the tree. [PLAN.md](PLAN.md) is the rest of the order: retrieval and routing, then evaluation, cost logs, and an API.

## How it works

The model does not run tools. It returns tool calls. `run_turn` in `loop.py` runs each client-side call and sends the result back with that call's id. The next model request includes the result. The turn ends when a response has no client-side tool calls, and the loop returns the response text.

The build order from here is [PLAN.md](PLAN.md). [PROMPT.md](PROMPT.md) is what to paste when starting the next milestone. The plan keeps this loop and adds the rest of the harness in order: chunking, embeddings, retrieval, routing, evaluation, domain tools, cost, and security cases.

On the Claude Messages API the same idea is a `tool_use` block, a `tool_result` carrying `tool_use_id`, and a stop when `stop_reason == "end_turn"`. That client is not in this tree. The code that runs today calls Grok through the xAI SDK (`xai.py`). `XaiConversation.sample` keeps calls whose type is `client_side_tool`, and `add_tool_result` sends `tool_result(..., tool_call_id=...)`.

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

Milestone 0 (this loop) is in the tree. The next milestone is chunking. Later milestones are listed in [PLAN.md](PLAN.md). Nothing after the loop is in the package yet.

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

`ToolRegistry.invoke` catches an unknown name, invalid JSON, a non-object payload, and any exception from the handler. It returns a JSON string `{"error": "..."}`. The loop appends that string as the tool result, then calls the model again. Division by zero is one of the cases `tests/test_tools.py` checks. An `is_error: true` field is not in this code.

### Paths stay inside the root

`list_directory` and `read_file` resolve the path and require it to be the root or a child of the root. A `..` segment that lands outside returns `{"error": "ValueError: Path is outside the working root: ..."}`. Symlinks are resolved before that check.

## Roadmap

Detail, behavior lists, and the "done when" check for each row are in [PLAN.md](PLAN.md). Status here is what the tree contains today.

| Milestone | What it adds | Status |
| --- | --- | --- |
| 0. Tool loop | xAI adapter, `calculate`, file tools inside `--root`, `max_steps`, offline tests | Done |
| 1. Chunking | Fixed size, overlap, sentence boundaries, heading hierarchy | Next |
| 2. Embeddings | Local 384-d vectors, cosine ranking, PCA figure saved to disk | Planned |
| 3. Grounded answers | Index a synthetic handbook, cite sources, abstain when retrieval is empty | Planned |
| 4. Metadata index | Section ids, labels, search terms, idempotent reindex | Planned |
| 5. Hybrid retrieval | Semantic, BM25, metadata lookup, reciprocal rank fusion | Planned |
| 6. Query routing | Rule router and a supervisor router with a rule fast path | Planned |
| 7. Evaluation | Question set, Recall@k, route checks, saved failures | Planned |
| 8. Policy tool | `search_policy` on the existing loop | Planned |
| 9. SQL tool | Read-only SQLite, parameterized queries, per-user scope | Planned |
| 10. Session state | Per-session memory, no process-global agent state | Planned |
| 11. Specialist router | Optional extra model call, recorded against the one-loop baseline | Planned |
| 12. Cost and traces | Usage, estimated USD, local JSONL trace, redaction | Planned |
| 13. Failure cases | Injection text in a chunk, bad tool args, wrong user, timeout after a read | Planned |
| 14. HTTP API | `POST /ask`, health check, fake-model tests, CI | Planned |

The loop, the ast calculator, and stderr lines for each tool call exist. A second provider client, per-tool timeouts, and an `is_error` field on tool results do not. Those land in milestone 13's error shape and milestone 14's API, unless a milestone needs a smaller piece sooner. The pytest suite covers the current loop and tools.

## Results

No measurements yet. Fill the cells from real runs in milestones 7 and 12. Leave a cell as TBD until that run exists.

### Caching

| | Input tokens | Output tokens | Cache read tokens | Cache write tokens | Latency p50 | Latency p95 | Cost USD |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Before caching | TBD (Milestone 12) | TBD (Milestone 12) | TBD (Milestone 12) | TBD (Milestone 12) | TBD (Milestone 12) | TBD (Milestone 12) | TBD (Milestone 12) |
| After caching | TBD (Milestone 12) | TBD (Milestone 12) | TBD (Milestone 12) | TBD (Milestone 12) | TBD (Milestone 12) | TBD (Milestone 12) | TBD (Milestone 12) |

### Eval accuracy

Retrieval first (milestone 7): Recall@k and whether the router picked the expected mode. Answer and SQL checks come after those tools exist. Model ids go in the table only after a real run.

| | Recall@5 | Route match | Abstain on unanswerable | Tokens | Latency | Cost USD |
| --- | --- | --- | --- | --- | --- | --- |
| Run 1 | TBD (Milestone 7) | TBD (Milestone 7) | TBD (Milestone 7) | TBD (Milestone 12) | TBD (Milestone 12) | TBD (Milestone 12) |

## Project structure

```text
.
├── .env.example
├── .gitignore
├── pyproject.toml
├── README.md
├── PLAN.md
├── PROMPT.md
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

## Related work

Retrieval, routing, the SQL tool, and the API stay in this repository, in the order in [PLAN.md](PLAN.md). A separate repo is only worth adding after this one has a measured baseline to compare against. There is no public link to add until that repo exists.

## License

There is no `LICENSE` file. Add one before this repo is public.
