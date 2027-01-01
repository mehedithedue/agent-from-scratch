# Evaluation

LLM-as-judge scoring, which is different from exact unit-test asserts.

- `00-llm-assistant-under-test/` — assistant plus the earlier exact-match tests
- `01-llm-as-judge/evaluation_dataset.py` — questions and reference answers
- `01-llm-as-judge/llm_assistant.py` — model under test
- `01-llm-as-judge/evaluator.py` — judge scores relevance and correctness
- `01-llm-as-judge/run_evaluation.py` — run the dataset and write `evaluation_report.json`

```bash
cd 01-llm-as-judge
python run_evaluation.py
```
