from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI
from pydantic import BaseModel, Field

llm = ChatOpenAI(model="gpt-4.1")

# reusable prompt
prompt = ChatPromptTemplate.from_messages([ 
    ("system", "You are an experienced software architect."),
    ("human", "{question}")
])

class ArchitectureResponse(BaseModel):
    architecture: str
    technologies: list[str]
    explanation: str

# structured output
structured_llm = llm.with_structured_output(
    ArchitectureResponse
)

# | <- compose the runnable components
chain = prompt | structured_llm

result = chain.invoke({
    "Design a scalable job portal"
})

print(result)