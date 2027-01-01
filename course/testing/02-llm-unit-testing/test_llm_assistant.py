
import unittest
from llm_assistant import LLMAssistant

class TestLLMAssistant(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Create one LLM application instance
        cls.assistant = LLMAssistant()

        # Evaluation dataset
        cls.test_cases = [
            {
                "id": "Q01",
                "question": "What is the capital of Bangladesh?",
                "expected": "Dhaka"
            },

            {
                "id": "Q02",
                "question": "What is 25 multiplied by 4?",
                "expected": "100"
            },

            {
                "id": "Q03",
                "question": "Which planet is known as the Red Planet?",
                "expected": "Mars"
            },

            {
                "id": "Q04",
                "question": "What does HTTP status code 404 mean?",
                "expected": "Resource not found"
            },

            {
                "id": "Q05",
                "question": "Is Python a compiled or interpreted language?",
                "expected": "Generally interpreted"
            },

            {
                "id": "Q06",
                "question": (
                    "What is the boiling point of water "
                    "at sea level in Celsius?"
                ),
                "expected": "100°C"
            }

        ]

        cls.results = []
        for test in cls.test_cases:
            answer = cls.assistant.ask(
                test["question"]
            )

            cls.results.append({
                "id": test["id"],
                "question": test["question"],
                "expected": test["expected"],
                "actual": answer
            })

            print("\n", test["id"])
            print("Question:", test["question"])
            print("Expected:", test["expected"])
            print("Actual:", answer)


    # TEST A: Check whether LLM returns an answer

    def test_llm_returns_a_response(self):
        for result in self.results:
            with self.subTest(test_id=result["id"]):
                self.assertTrue(
                    result["actual"].strip(),
                    "LLM returned an empty response"
                )


    # TEST B: Exact Match Testing
    def test_exact_match_against_reference(self):
        for result in self.results:
            with self.subTest(test_id=result["id"]):
                self.assertEqual(
                    result["actual"].strip(),
                    result["expected"]
                )

if __name__ == "__main__":
    unittest.main(verbosity=2)
