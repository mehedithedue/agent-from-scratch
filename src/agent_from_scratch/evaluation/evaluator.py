
import json
import os
from openai import OpenAI

class LLMEvaluator:

    def __init__(self):
        self.client = OpenAI(
            api_key=os.getenv("OPENAI_API_KEY")
        )
        self.model = os.environ.get("OPENAI_JUDGE_MODEL", os.environ.get("OPENAI_MODEL", "gpt-5.5"))

    def evaluate(self, question, reference, actual):
        prompt = f"""
            You are an expert AI response evaluator.
            Evaluate the following LLM response.

            QUESTION:
            {question}

            REFERENCE ANSWER:
            {reference}

            ACTUAL RESPONSE:
            {actual}

            Evaluate using these two metrics.

            1. RELEVANCE SCORE:

            0 = Irrelevant
            1 = Partially relevant
            2 = Fully relevant

            2. CORRECTNESS SCORE:

            0 = Incorrect or contradictory
            1 = Partially correct or incomplete
            2 = Fully correct

            Important instructions:

            - Compare the meaning, not exact wording.
            - Accept semantically equivalent answers.
            - Do not penalize additional correct explanations.
            - Penalize unsupported or contradictory claims.
            - Use the reference answer as the factual standard.
            - If the reference is insufficient to judge a claim,
            explain the uncertainty rather than guessing.

            Return ONLY valid JSON in this format:

            {{
                "relevance_score": 0,
                "correctness_score": 0,
                "reason": "Brief explanation"
            }}
        """
        response = self.client.responses.create(
            model=self.model,
            input=prompt
        )

        result = json.loads(response.output_text)
        relevance = int(result["relevance_score"])
        correctness = int(result["correctness_score"])
        if relevance not in (0, 1, 2):
            raise ValueError("Invalid relevance score")
        if correctness not in (0, 1, 2):
            raise ValueError("Invalid correctness score")
        return {
            "relevance_score": relevance,
            "correctness_score": correctness,
            "reason": result["reason"]
        }

    def calculate_score(self, relevance, correctness):
        # Relevance weight: 30%
        # Correctness weight: 70%
        score = (
            (relevance / 2) * 30
            +
            (correctness / 2) * 70
        )
        return round(score, 2)

    def evaluate_and_score(
        self,
        question,
        reference,
        actual
    ):

        evaluation = self.evaluate(
            question,
            reference,
            actual
        )

        score = self.calculate_score(
            evaluation["relevance_score"],
            evaluation["correctness_score"]
        )

        # Pass threshold = 80
        passed = (
            score >= 80
            and evaluation["correctness_score"] >= 1
        )
        evaluation["overall_score"] = score
        evaluation["status"] = (
            "PASS" if passed else "FAIL"
        )
        return evaluation
    
    #### evaluation #####
    # correctness score - 0,1,2
    # relevance score - 0,1,2
    # reason - string
    # overall score - float (0-100)
    # status - PASS/FAIL
