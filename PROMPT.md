# Prompts

Two prompts. The first is what to paste when you implement the next milestone. The second is the prompt that produced `README.md` and `PLAN.md`, if you ever want to regenerate them after the tree changes.

## 1. Implement the next milestone

Copy the block below into a new chat. Replace `MILESTONE` with one number, for example `1`. Do not ask it to do the next milestone in the same change.

```text
You are implementing one milestone in /home/sisir/projects/agent-from-scratch.

Read these files before you edit:
- README.md (current behavior and the status table)
- PLAN.md (only Milestone MILESTONE, plus "Rules that apply to every milestone")
- src/agent_from_scratch/loop.py, tools.py, and the tests

Then implement Milestone MILESTONE only.

Constraints:
- Re-implement the behaviors listed in that milestone. Do not copy source files from any other project.
- Match the package that is already here: src layout, Python 3.10, pytest, no agent framework.
- The model proposes tool calls. Python runs them. Tool errors stay JSON strings from ToolRegistry.invoke.
- Default tests must pass with no API key and no network. Put model calls and embedding downloads behind an explicit command.
- Do not add secrets, and do not commit .env, chroma data, or trace logs.
- Do not start the following milestone.
- When the milestone's "Done when" check is met, update that row in the README status table.
- If a behavior in the milestone is ambiguous, pick the simpler option and say what you picked in the reply.

Run pytest and report the result. If you could not run a live model or a model download, say that separately from the test result.
```

Suggested order: 1, then 2, then 3, and so on. Milestone 0 is already done.

## 2. Regenerate the README and the plan

Use this only when the learning notes or this repo have changed enough that the plan is stale. It writes docs. It does not implement a milestone.

```text
Read the Python sources and docs in the learning workspace, one folder at a time: chunking, embedding (including the hybrid retriever, BM25, metadata scores, RRF, the rule router, and the supervisor fast path), rag, agents, banking, and cost. Skip virtualenvs and caches.

Read /home/sisir/projects/agent-from-scratch as it exists today, including README.md, so you do not describe unfinished milestones as done and you keep the README in the same voice: the project states the engineering constraints, with no name, job title, or years of experience.

Write or update, in agent-from-scratch:
- README.md: what runs today, how to install and test, and a status table.
- PLAN.md: one sequential plan I will implement myself, milestone by milestone. Include the complex behaviors that already exist in the learning drafts (chunking, cosine vs PCA, grounded RAG, section metadata, BM25, metadata scoring, reciprocal rank fusion, auto vs supervisor routing, evaluation, tools, session state, SQL authorization, token cost, traces, and failure cases), upgraded so the result is one tested package with a synthetic corpus.
- PROMPT.md: keep the implement-one-milestone prompt.

Do not copy draft source into the repo. Do not claim a command was run unless you ran it. Do not mark a milestone done unless the code for it is in the tree.
```
