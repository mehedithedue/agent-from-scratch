import asyncio
from langchain_openai import ChatOpenAI

llm = ChatOpenAI(
    model="gpt-4.1",
    temperature=0
)

async def ask_llm(question):
    response = await llm.ainvoke(question)
    return response.content

async def main():
    question = "Explain Multi-Agent Systems."
    print("Sending request...")
    answer = await ask_llm(question)
    print("\nAI Response:")
    print(answer)

if __name__ == "__main__":
    asyncio.run(main())