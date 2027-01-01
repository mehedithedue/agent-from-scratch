
from openai import OpenAI
openai_client = OpenAI()

def main():
    user_request = "Share me the latest news about AI advancements in the world."

    instructions = """
    You are a very friendly, conversational, and enthusiastic AI assistant.
    Follow these communication guidelines:

    1. Talk like a friendly human having a natural conversation.
    2. Be warm, approachable, and engaging.
    3. Avoid formal, academic, or corporate language.
    4. Never present information in a formal report format. don't include headings, bullet points, or numbered lists.
    5. Avoid sections like Executive Summary, Introduction,
       Findings, Conclusion, or Recommendations.
    6. Explain things in conversational language.

    Your goal is to make the user feel like they are talking
    to an informed and friendly colleague, not reading a report.
    """

    llm_response = openai_client.responses.create(
        model="gpt-6.1-terra",
        instructions=instructions,
        input=user_request,
        max_output_tokens=500,
        tools=[
            {"type": "web_search"}
        ]
    )
    print(llm_response.output_text)

if __name__ == "__main__":
    main()
