# agent-from-scratch

A hand-written tool loop on the xAI SDK. The employee-policy assistant around it is planned.

![Python 3.10+](https://img.shields.io/badge/python-3.10%2B-3776AB)
![CI](https://github.com/mehedithedue/agent-from-scratch/actions/workflows/ci.yml/badge.svg)

## What this is

A policy question needs a cited handbook section, or an abstention when the handbook has nothing on it, and an account lookup can read only the session's own customer. The approach is a hand-written tool loop on the xAI SDK, with no framework, so retrieval, routing, tools, safety, cost, and evals stay visible and tested. Only the loop in `loop.py` is in the tree today; MCP, a second provider, and a LangGraph comparison on the same evals are planned.

## Principles

Rules for every milestone. The embedding and retrieval rules apply when those milestones are built.

- The model proposes. Python executes.
- A JSON schema describes arguments. It does not grant permission.
- Secrets stay in `.env`.
- The same embedding model encodes documents and questions.
- Cosine similarity is the ranking. A PCA plot is only a picture.
- Tool failures return a JSON error string the model can read.
- Default tests pass with no API key and no network.
- No measured number goes in this README until a real run produced it.

## Where it's going

```mermaid
flowchart TD
  Q[Question] --> F[FastAPI]
  F --> L[Agent loop]
  L --> SP[search_policy]
  L --> QA["query_account\nread-only SQLite"]
  L --> Sess[Session]
  L --> Tr[JSONL trace]
  SP --> R{"Router\nrules / supervisor"}
  R --> Sem["Semantic\npgvector"]
  R --> Bm[BM25]
  R --> Meta[Metadata]
  R --> Hyb[Hybrid RRF]
  Sem --> A[Answer with citations]
  Bm --> A
  Meta --> A
  Hyb --> A
  MCP["MCP server\nexposes the tools"] --- SP
  MCP --- QA
```

Target architecture. The [Roadmap](#roadmap) shows what exists today. The CLI in the quickstart stays; FastAPI is milestone 14.

## How the loop works

The model does not run tools. It returns tool calls. `run_turn` in `loop.py` runs each client-side call and sends the result back with that call's id. The next model request includes the result. The turn ends when a response has no client-side tool calls, and the loop returns the response text.

The build order from here is the roadmap below. Behavior lists are in [PLAN.md](PLAN.md). [PROMPT.md](PROMPT.md) is what to paste when starting the next milestone. The plan keeps this loop and adds the rest around it: chunking, embeddings, retrieval, routing, evaluation, domain tools, cost, security cases, an HTTP API, MCP, a second provider, and a LangGraph comparison.

On the Claude Messages API the same idea is a `tool_use` block, a `tool_result` carrying `tool_use_id`, and a stop when `stop_reason == "end_turn"`. That client is not in this tree. The code that runs today calls Grok through the xAI SDK (`xai.py`). `XaiConversation.sample` keeps calls whose type is `client_side_tool`, and `add_tool_result` sends `tool_result(..., tool_call_id=...)`.

```mermaid
sequenceDiagram
    participant User
    participant AgentLoop as Agent loop
    participant API as xAI API
    participant Tool
    User->>AgentLoop: question
    AgentLoop->>API: messages and tool schemas
    API-->>AgentLoop: tool call with id
    AgentLoop->>Tool: run the named function
    Tool-->>AgentLoop: result string
    AgentLoop->>API: tool_result for that id
    API-->>AgentLoop: text, no tool calls
    AgentLoop-->>User: answer
```

If the model is still requesting tools after `max_steps` calls (default 8), the loop returns `Stopped after N model calls without a final answer.`

## Current status

The loop works against `grok-4.7`. Tools are `calculate`, `list_directory`, and `read_file`. `calculate` evaluates arithmetic by walking an `ast` tree. The file tools resolve paths and refuse anything outside `--root`. `read_file` returns at most 20,000 characters and sets `truncated` when it cuts the file. Unknown tools, bad JSON, and exceptions from a handler come back as JSON `{"error": "..."}`, not as an `is_error` flag. There is no `get_time` tool, no per-tool timeout, and no dump of the raw HTTP request. `pytest` covers the calculator, the path check, and the loop with a scripted conversation. Those tests do not call the API.

Milestone 0 (this loop) is in the tree. Milestone 0.5 added the MIT license and GitHub Actions running `pytest` on push and on pull requests to `main`. Dependencies are the xAI SDK and pytest. The next milestone is 1, chunking. Nothing after the loop is in the package yet.

The loop, the ast calculator, and stderr lines for each tool call exist. A second provider client, per-tool timeouts, and an `is_error` field on tool results do not. The second provider is milestone 16. Per-tool timeouts and an `is_error` field are not on the roadmap.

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

The model's own text is printed on stdout. No live run is pasted here.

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

| # | Milestone | What it adds | Skills it shows | Status |
| --- | --- | --- | --- | --- |
| 0 | Tool loop | xAI adapter, `calculate` (ast), file tools inside `--root`, `max_steps`, JSON tool errors, offline tests | LLM tool calling, safe evaluation, testing | ✅ Done |
| 0.5 | Repo hygiene | MIT LICENSE, GitHub Actions running `pytest` on push | CI | ✅ Done |
| 1 | Chunking | Fixed size, overlap, sentence-aware window, heading hierarchy with parent headings | Text processing, edge-case tests | 🚧 Next |
| 2 | Embeddings | Local all-MiniLM-L6-v2 (384-d), cosine ranking, PCA figure saved to disk | Embeddings, vector similarity | ⬜ Planned |
| 3 | Index and grounded answer | Synthetic handbook in `data/handbook/`, chunks persisted in **Postgres + pgvector (Docker)** with the embedding model and schema version recorded, top-k retrieval, answers only from retrieved excerpts with section citations, no model call when retrieval is empty. The answer is a validated **Pydantic** model (`answer`, `citations`, `abstained`) | RAG, PostgreSQL, pgvector, structured output | ⬜ Planned |
| 4 | Metadata on each chunk | Section and subsection ids like `HR-06.02`, search labels and terms, hierarchy included in embedded text, idempotent reindex with no stale ids | Document modeling | ⬜ Planned |
| 5 | Four ways to retrieve | Semantic (pgvector), hand-written BM25 (k1=1.5, b=0.75, no library), weighted metadata lookup, and hybrid Reciprocal Rank Fusion (k=60) | Hybrid search, ranking | ⬜ Planned |
| 6 | Choose a retrieval mode | Rule router built from the index vocabulary, plus a supervisor model call with a rules fast path and rule fallback on bad JSON | Routing, cost control | ⬜ Planned |
| 7 | Evaluation | `evals/questions.jsonl` (20 to 50 rows, tagged), Recall@k, route match, abstain checks, saved failures | Retrieval evals | ⬜ Planned |
| 8 | Policy search as a tool | `search_policy` on the existing `ToolRegistry`, no second loop | Tool design | ⬜ Planned |
| 9 | Read-only account tool | Synthetic banking schema in SQLite, `query_account` with fixed parameterized operations. The application sets the customer id. The model never sends SQL or chooses whose rows to read | SQL safety, authorization | ⬜ Planned |
| 10 | Session state | A `Session` object per CLI session or API request, no module-level globals, isolation test | State management | ⬜ Planned |
| 11 | Specialist router | Optional, behind a flag. One supervisor call picks from an allowlist, measured against the single loop | Multi-agent trade-offs | ⬜ Planned |
| 12 | Cost and traces | Usage per call, estimated USD from a dated price table (null when unknown), latency, local JSONL trace with redaction, prompt-caching before and after when the provider reports cached tokens | Observability, cost optimization | ⬜ Planned |
| 13 | Failure cases | Prompt-injection text in a retrieved chunk, `calculate("1/0")` and `__import__`, `../.env` outside root, another customer's id, empty retrieval, and a raising tool. All of these are offline pytest cases | AI security testing | ⬜ Planned |
| 14 | HTTP API | FastAPI `GET /health`, `POST /ask` (question and session id return answer, route, and citation ids), injected model client, scripted-model tests in CI. Streaming comes after that is green | FastAPI, API design | ⬜ Planned |
| 15 | MCP | Expose `search_policy` and `query_account` as an MCP server. The loop becomes an MCP client that discovers tools dynamically | Model Context Protocol | ⬜ Planned |
| 16 | Second provider | A Claude adapter behind the same four-method interface as `xai.py`. Evals run on both | Provider abstraction, model comparison | ⬜ Planned |
| 17 | Framework comparison | The same agent rebuilt in LangGraph with Langfuse tracing, measured against the raw loop on the milestone 7 eval set, with a write-up of what the framework gives and hides | LangGraph, LangChain ecosystem, Langfuse | ⬜ Planned |

## Results

No measurements yet. Fill a cell from a real run for that milestone. Leave it TBD until that run exists.

### Embedding rank

| | Top cosine score |
| --- | --- |
| Leave question | TBD (Milestone 2) |

### Retrieval

| | Recall@5 | Route match | Abstain rate |
| --- | --- | --- | --- |
| Eval set | TBD (Milestone 7) | TBD (Milestone 7) | TBD (Milestone 7) |

### Specialist router vs single loop

| | Model calls |
| --- | --- |
| Single loop | TBD (Milestone 11) |
| Specialist router | TBD (Milestone 11) |

### Cost and caching

| | Input tokens | Output tokens | Cached tokens | Latency p50 | Latency p95 | USD |
| --- | --- | --- | --- | --- | --- | --- |
| Before caching | TBD (Milestone 12) | TBD (Milestone 12) | TBD (Milestone 12) | TBD (Milestone 12) | TBD (Milestone 12) | TBD (Milestone 12) |
| After caching | TBD (Milestone 12) | TBD (Milestone 12) | TBD (Milestone 12) | TBD (Milestone 12) | TBD (Milestone 12) | TBD (Milestone 12) |

### Provider comparison

Same milestone 7 metrics, one run per provider.

| | Recall@5 | Route match | Abstain rate |
| --- | --- | --- | --- |
| xAI | TBD (Milestone 16) | TBD (Milestone 16) | TBD (Milestone 16) |
| Claude | TBD (Milestone 16) | TBD (Milestone 16) | TBD (Milestone 16) |

### Raw loop vs LangGraph

Same milestone 7 metrics. The write-up of what LangGraph gives and hides is also TBD (Milestone 17).

| | Recall@5 | Route match | Abstain rate |
| --- | --- | --- | --- |
| Raw loop | TBD (Milestone 17) | TBD (Milestone 17) | TBD (Milestone 17) |
| LangGraph | TBD (Milestone 17) | TBD (Milestone 17) | TBD (Milestone 17) |

## Project structure

Files in the tree today. Virtualenv, caches, and `.env` are gitignored.

```text
.
├── .env.example
├── .github/
│   └── workflows/
│       └── ci.yml
├── .gitignore
├── LICENSE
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

## License

MIT. See [LICENSE](LICENSE).
