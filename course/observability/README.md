# Observability

Measure and trace agent runs.

- `00-base-multi-agent-before-tracking/multi_agent.py` — original supervisor system
- `01-manual-token-and-cost-tracking/token_cost.py` — token counts, cached tokens, USD cost, latency
- `02-langfuse-tracing/token_cost_using_langfuse.py` — Langfuse traces for supervisor and specialists

Fill Langfuse keys in `02-langfuse-tracing/.env` before running the traced version.
