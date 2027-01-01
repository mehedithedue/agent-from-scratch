
from typing import TypedDict
from langgraph.graph import StateGraph, START, END
class StudentState(TypedDict):
    marks: int
    result: str

def check_marks(state: StudentState):
    if state["marks"] >= 40:
        return {"result": "pass"}
    return {"result": "fail"}

def decide(state: StudentState):
    return state["result"]

def passed(state: StudentState):
    return {"result": "Congratulations! You Passed."}

def failed(state: StudentState):
    return {"result": "Sorry! You Failed."}

graph = StateGraph(StudentState)
graph.add_node("check", check_marks)
graph.add_node("passed", passed)
graph.add_node("failed", failed)
graph.add_edge(START, "check")
graph.add_conditional_edges(
    "check",
    decide,
    {
        "pass": "passed",
        "fail": "failed"
    }
)

graph.add_edge("passed", END)
graph.add_edge("failed", END)
app = graph.compile()
result = app.invoke({"marks": 75, "result": ""})
print(result)
