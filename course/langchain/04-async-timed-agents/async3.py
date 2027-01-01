
import asyncio
import time
from langchain_openai import ChatOpenAI

llm = ChatOpenAI(
    model="gpt-4.1",
    temperature=0
)

async def ask_agent(name, question):
    start = time.perf_counter()

    print(f"[START] {name}")

    response = await llm.ainvoke(question)

    elapsed = time.perf_counter() - start

    print(f"[DONE]  {name} | {elapsed:.2f} seconds")

    return name, response.content


async def main():
    start = time.perf_counter()

    tasks = [
        ask_agent("RAG Agent", "Explain RAG in 100 words."),
        ask_agent("MCP Agent", "Explain MCP in 100 words."),
        ask_agent("LangGraph Agent", "Explain LangGraph in 100 words.")
    ]

    results = await asyncio.gather(*tasks)

    total = time.perf_counter() - start

    print("\n--- ALL RESULTS ---")

    for name, content in results:
        print(f"\n{name}:")
        print(content)

    print(f"\nTotal execution time: {total:.2f} seconds")


asyncio.run(main())
