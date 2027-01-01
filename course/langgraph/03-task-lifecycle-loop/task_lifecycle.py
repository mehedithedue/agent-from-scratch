import random
from typing import TypedDict
from langgraph.graph import StateGraph, START, END

# 1. Define State
class TaskState(TypedDict):
    title: str
    test_result: str
    attempts: int
    status: str

# 2. Define Nodes
def development(state: TaskState):
    attempt = state["attempts"] + 1
    print(f"\n[DEVELOPMENT] Working on: {state['title']}")
    print(f"Development Attempt: {attempt}")
    return {
        "attempts": attempt,
        "status": "In Development"
    }


def testing(state: TaskState):

    print("\n[TESTING] Testing:", state["title"])

    # Randomly select test result
    result = random.choice(["success", "fail"])

    print("Test Result:", result.upper())

    return {
        "test_result": result
    }


def decide_test(state: TaskState):

    if state["test_result"] == "success":
        return "success"

    if state["attempts"] >= 5:
        return "blocked"

    return "fail"


def deployment(state: TaskState):

    print("\n[DEPLOYMENT] Deploying:", state["title"])

    return {
        "status": "Deployed"
    }


def resolved(state: TaskState):

    print("\n[RESOLVED] Task completed successfully!")

    return {
        "status": "Resolved"
    }


def blocked(state: TaskState):

    print("\n[BLOCKED] Maximum attempts reached!")

    return {
        "status": "Blocked"
    }


# 3. Build Graph
graph = StateGraph(TaskState)

graph.add_node("development", development)
graph.add_node("testing", testing)
graph.add_node("deployment", deployment)
graph.add_node("resolved", resolved)
graph.add_node("blocked", blocked)


# 4. Define Workflow
graph.add_edge(START, "development")

graph.add_edge("development", "testing")

graph.add_conditional_edges(
    "testing",
    decide_test,
    {
        "fail": "development",
        "success": "deployment",
        "blocked": "blocked"
    }
)

graph.add_edge("deployment", "resolved")
graph.add_edge("resolved", END)
graph.add_edge("blocked", END)


# 5. Compile Graph
app = graph.compile()


# 6. Execute Graph
result = app.invoke({
    "title": "Implement User Login",
    "test_result": "",
    "attempts": 0,
    "status": ""
})

# 7. Final Report
print("\n========== TASK REPORT ==========")
print("Task:", result["title"])
print("Total Attempts:", result["attempts"])
print("Final Status:", result["status"])
print("================================")