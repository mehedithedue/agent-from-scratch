import asyncio
from langchain_openai import ChatOpenAI

llm = ChatOpenAI(
    model="gpt-4.1",
    temperature=0
)
async def main():

    questions = [
        "Explain RAG",
        "Explain MCP",
        "Explain LangGraph"
    ]
    tasks = [
        llm.ainvoke(question) for question in questions
    ]
    responses = await asyncio.gather(*tasks)
    for i, response in enumerate(responses, 1):
        print(f"\nResponse {i}:")
        print(response.content)

asyncio.run(main())