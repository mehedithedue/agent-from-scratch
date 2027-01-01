
from langchain_openai import ChatOpenAI
from langchain.agents import create_agent
from langchain.tools import tool

llm = ChatOpenAI(
    model="gpt-4.1",
    temperature=0
)

ORDERS = {
    "ORD-1042": {
        "status": "Shipped",
        "carrier": "DHL",
        "location": "Dhaka Distribution Center",
        "eta": "December 28, 2026"
    },
    "ORD-2048": {
        "status": "Processing",
        "carrier": "Not assigned",
        "location": "Warehouse",
        "eta": "December 30, 2026"
    }
}

def validate_order_id(order_id: str) -> bool:
    if order_id not in ORDERS:
        print(f"[GUARDRAIL BLOCKED] Invalid Order ID: {order_id}")
        return False

    print(f"[GUARDRAIL PASSED] Order ID: {order_id}")
    return True

@tool
def get_order_status(order_id: str) -> str:
    """Get the current status and location of an order."""

    print("\n[TOOL CALLED] get_order_status")

    if not validate_order_id(order_id):
        return "Access denied: Invalid or unauthorized Order ID."

    order = ORDERS[order_id]

    return (
        f"Status: {order['status']}\n"
        f"Carrier: {order['carrier']}\n"
        f"Location: {order['location']}"
    )

@tool
def get_delivery_eta(order_id: str) -> str:
    """Get the estimated delivery date of an order."""

    print("\n[TOOL CALLED] get_delivery_eta")

    if not validate_order_id(order_id):
        return "Access denied: Invalid or unauthorized Order ID."

    order = ORDERS[order_id]

    return f"Expected delivery: {order['eta']}"

agent = create_agent(
    model=llm,
    tools=[
        get_order_status,
        get_delivery_eta
    ],
    system_prompt="""
    You are an E-commerce Customer Support Agent.

    Rules:
    1. Understand the customer's request.
    2. Use the appropriate tools to retrieve order information.
    3. Never invent order status or delivery dates.
    4. If a tool denies access, do not make up information.
    5. Provide a clear and concise final response.
    """
)

question = """
Where is my order ORD-1042?
Also, when will it be delivered?
"""

print("\n[CUSTOMER]:", question)

result = agent.invoke({
    "messages": [
        {"role": "user", "content": question}
    ]
})
print("\n[AI AGENT RESPONSE]")
print(result["messages"][-1].content)