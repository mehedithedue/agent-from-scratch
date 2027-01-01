from langchain_openai import ChatOpenAI
from langchain_core.prompts import (ChatPromptTemplate,MessagesPlaceholder)
from langchain_core.chat_history import InMemoryChatMessageHistory
from langchain_core.runnables.history import RunnableWithMessageHistory
from langchain_core.output_parsers import StrOutputParser


# 1. Initialize LLM
llm = ChatOpenAI(
    model="gpt-4.1",
    temperature=0.7
)

# 2. Create Prompt Template
prompt = ChatPromptTemplate.from_messages([
    ("system", """
        You are a helpful personal assistant.
        Remember the user's information from the conversation.
        Use previous conversation context when answering.
    """),
    MessagesPlaceholder(variable_name="history"),
    ("human", "{input}")
])

# 3. Create Chain
chain = prompt | llm | StrOutputParser()

# 4. In-memory conversation storage
store = {}

def get_session_history(session_id):

    if session_id not in store:
        store[session_id] = InMemoryChatMessageHistory()

    return store[session_id]


# 5. Add Conversation Memory to Chain
chatbot = RunnableWithMessageHistory(
    chain,
    get_session_history,
    input_messages_key="input",
    history_messages_key="history"
)


# 6. Chat Loop
def main():

    print("LangChain Memory Chatbot Started!")
    print("Type 'exit' to quit.\n")

    while True:

        user_input = input("You: ")

        if user_input.lower() == "exit":
            break

        response = chatbot.invoke(
            {"input": user_input},
            config={
                "configurable": {
                    "session_id": "user_101"
                }
            }
        )
        print("\nAssistant:", response, "\n")

if __name__ == "__main__":
    main()
