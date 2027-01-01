from langchain_openai import ChatOpenAI

llm = ChatOpenAI(
    model="gpt-4.1",
    temperature=0.7
)

while True:
    user_prompt = input(
        "What is your query. Type 'exit' to quit: "
    )

    if user_prompt.lower() == "exit":
        break

    response = llm.invoke(user_prompt)
    print("\n", response.content)