
import os
from openai import OpenAI

class LLMAssistant:
    def __init__(self):
        self.client = OpenAI(
            api_key=os.environ.get("OPENAI_API_KEY")
        )

        self.model = os.environ.get(
            "OPENAI_MODEL",
            "gpt-5.5"
        )

    def ask(self, question):
        response = self.client.responses.create(
            model=self.model,
            input=question
        )
        return response.output_text


# Application usage
if __name__ == "__main__":
    assistant = LLMAssistant()
    answer = assistant.ask(
        "What is the capital of Bangladesh?"
    )
    print("LLM Response:", answer)
