
from typing import TypedDict
from langgraph.graph import StateGraph, START, END

# 1. Define State
class MyState(TypedDict):
    name: str
    message: str

# 2. Define Node
def greet(state: MyState):
    return {
        "message": f"Hello, {state['name']}!"
    }

# 3. Create Graph
graph = StateGraph(MyState)

# 4. Add Node
graph.add_node("greet", greet)

# 5. Connect Nodes
graph.add_edge(START, "greet")
graph.add_edge("greet", END)
# START -> greet -> END

# 6. Compile
app = graph.compile() #Convert to Executable Application

# 7. Execute
result = app.invoke({
    "name": "Pulok",
    "message": ""
})

print(result)
