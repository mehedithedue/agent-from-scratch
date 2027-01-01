# Guardrails

Checks that run before a tool is allowed to act.

- `01-employee-agent-tool-guardrails/agentic.py` — allow only known tools, require `CONFIRM DELETE`, validate salary and IDs
- `02-order-id-validation-guardrail/tool_calling.py` — reject unknown order IDs
