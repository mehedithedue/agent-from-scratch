# pip install -U langchain langchain-openai
from langchain_openai import ChatOpenAI

llm = ChatOpenAI(
    model="gpt-4.1",
    temperature=2 #,  # Adjust the temperature for creativity (0 = deterministic, higher values = more creative)
)

response = llm.invoke(
    "Explain RAG in simple terms, using two lines of text and a bullet point list with three items."
)

print(response.content)