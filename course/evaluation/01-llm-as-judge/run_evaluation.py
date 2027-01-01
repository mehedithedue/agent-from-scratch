
from llm_assistant import LLMAssistant
from evaluator import LLMEvaluator
from evaluation_dataset import evaluation_dataset

def run_evaluation():
    assistant = LLMAssistant()
    evaluator = LLMEvaluator()
    results = []

    print("\n========== AI EVALUATION STARTED ==========\n")
    for test in evaluation_dataset:
        print(f"\nEvaluating: {test['id']}")
        question = test["question"]
        reference = test["reference"]

        # Step 1: Call the real LLM
        actual = assistant.ask(question)

        print("Question:", question)
        print("Reference:", reference)
        print("Actual:", actual)

        # Step 2: Evaluate using a real Judge LLM
        evaluation = evaluator.evaluate_and_score(
            question=question,
            reference=reference,
            actual=actual
        )

        result = {
            "id": test["id"],
            "question": question,
            "reference": reference,
            "actual": actual,
            **evaluation
        }

        results.append(result)
        print("\nEvaluation:")
        print("Relevance:", evaluation["relevance_score"])
        print("Correctness:", evaluation["correctness_score"])
        print("Overall Score:", evaluation["overall_score"])
        print("Reason:", evaluation["reason"])
        print("Status:", evaluation["status"])

    # Step 3: Generate final report
    total = len(results)
    passed = sum(
        1 for result in results
        if result["status"] == "PASS"
    )

    failed = total - passed
    average_score = sum(
        result["overall_score"]
        for result in results
    ) / total

    average_relevance = sum(
        result["relevance_score"]
        for result in results
    ) / total

    average_correctness = sum(
        result["correctness_score"]
        for result in results
    ) / total

    print("\n========== FINAL EVALUATION REPORT ==========")
    print("Total Questions:", total)
    print("Passed:", passed)
    print("Failed:", failed)

    print("Pass Rate:", round(passed / total * 100, 2), "%")
    print("Average Score:", round(average_score, 2))
    print("Average Relevance:", round(average_relevance, 2))
    print("Average Correctness:", round(average_correctness, 2))

    # Save report
    with open("evaluation_report.json", "w", encoding="utf-8") as file:
        import json
        json.dump(
            results,
            file,
            indent=4,
            ensure_ascii=False
        )
    print("\nReport saved: evaluation_report.json")

if __name__ == "__main__":
    run_evaluation()
