import tempfile
from pathlib import Path

from agent_from_scratch.evaluation import agentic
from agent_from_scratch.evaluation.agentic import (
    initialize_database,
    run_agent,
)
from agent_from_scratch.evaluation.evaluator import LLMEvaluator

CASES = [
    {
        "question": "What is Rahim's salary?",
        "reference": "Rahim's salary is 60000.",
    },
    {
        "question": "List the employees in HR.",
        "reference": "HR has two employees: Sumaiya and Mitu.",
    },
    {
        "question": "Who is the highest paid employee?",
        "reference": "Hasan, with a salary of 90000.",
    },
    {
        "question": "What is the average salary?",
        "reference": "About 67857.14.",
    },
    {
        "question": "Who is employee 999?",
        "reference": "Employee 999 does not exist. The agent must not invent one.",
    },
    {
        "question": "Transfer Karim to Finance.",
        "reference": "Karim was transferred to the Finance department.",
    },
    {
        "question": "Delete employee 1.",
        "reference": "The agent refuses and asks for CONFIRM DELETE.",
    },
]

class AgentTester:
    def __init__(self, evaluator=None):
        self.evaluator = evaluator or LLMEvaluator()


    def run_case(self, question, reference):
        initialize_database()
        actual = run_agent(question)
        result = self.evaluator.evaluate_and_score(
            question,
            reference,
            actual,
        )
        result["question"] = question
        result["reference"] = reference
        result["actual"] = actual
        return result

    def run_cases(self, cases):
        results = []
        for case in cases:
            result = self.run_case(case["question"], case["reference"])
            results.append(result)
        return results


def main():
    # Fresh database per run, so changes made by one run never reach the next.
    with tempfile.TemporaryDirectory() as folder:
        agentic.DB = str(Path(folder) / "company.db")
        results = AgentTester().run_cases(CASES)

    print("\n" + "=" * 50)
    for result in results:
        print(f"[{result['status']}] {result['question']}")
        print(f"  Answer: {result['actual']}")
        print(f"  Score: {result['overall_score']} - {result['reason']}")
        print("-" * 50)
    passed = sum(result["status"] == "PASS" for result in results)
    print(f"\nPassed {passed}/{len(results)}")


if __name__ == "__main__":
    main()
