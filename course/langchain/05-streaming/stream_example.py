from langchain_openai import ChatOpenAI

llm = ChatOpenAI(
    model="gpt-4.1",
    temperature=0
)

question = "Explain Agentic AI with practical examples."

print("AI: ", end="", flush=True)

for chunk in llm.stream(question):
    print(chunk.content, end="", flush=True)

print("\n")