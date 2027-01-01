import os
import json
from dataclasses import dataclass
from typing import Any
from openai import OpenAI, OpenAIError

client = OpenAI()
MODEL = "gpt-5.6"

MAX_TOOL_ROUNDS = 6

@dataclass
class AgentState:
    current_order_id: str | None = None
    previous_response_id: str | None = None
agent_state = AgentState()

ORDERS = {

    "1234": {
        "status": "Shipped",
        "location": "Dhaka Sorting Hub",
        "expected_delivery": "December 3, 2026",
        "tracking_number": "BD-TRK-1234",
        "payment_status": "Paid",
        "total_amount": 4250,
        "currency": "BDT",

        "items": [
            {
                "name": "Wireless Mouse",
                "quantity": 1,
                "unit_price": 850
            },
            {
                "name": "Mechanical Keyboard",
                "quantity": 1,
                "unit_price": 3400
            }
        ],

        "tracking_history": [
            {
                "date": "November 29, 2026",
                "status": "Order Placed",
                "location": "Dhaka"
            },
            {
                "date": "November 30, 2026",
                "status": "Packed",
                "location": "Dhaka Warehouse"
            },
            {
                "date": "December 1, 2026",
                "status": "Shipped",
                "location": "Dhaka Sorting Hub"
            }
        ]
    },


    "5678": {
        "status": "Delivered",
        "location": "Chittagong",
        "expected_delivery": "November 29, 2026",
        "tracking_number": "BD-TRK-5678",
        "payment_status": "Paid",
        "total_amount": 2500,
        "currency": "BDT",

        "items": [
            {
                "name": "Bluetooth Speaker",
                "quantity": 1,
                "unit_price": 2500
            }
        ],

        "tracking_history": [
            {
                "date": "November 25, 2026",
                "status": "Order Placed",
                "location": "Dhaka"
            },
            {
                "date": "November 26, 2026",
                "status": "Packed",
                "location": "Dhaka Warehouse"
            },
            {
                "date": "November 27, 2026",
                "status": "Shipped",
                "location": "Chittagong Hub"
            },
            {
                "date": "November 29, 2026",
                "status": "Delivered",
                "location": "Chittagong"
            }
        ]
    }
}

def remember_current_order(order_id: str) -> dict:
    order = ORDERS.get(order_id)
    if not order:
        return {
            "success": False,
            "message": f"Order {order_id} was not found."
        }
    agent_state.current_order_id = order_id
    return {
        "success": True,
        "message": "Current order has been saved.",
        "current_order_id": order_id
    }

def get_order(order_id: str) -> dict | None:
    order = ORDERS.get(order_id)
    if order:
        agent_state.current_order_id = order_id
    return order

def get_order_status(order_id: str) -> dict:
    order = get_order(order_id)
    if not order:
        return {
            "success": False,
            "message": "Order not found."
        }

    return {
        "success": True,
        "order_id": order_id,
        "status": order["status"],
        "location": order["location"],
        "expected_delivery": order["expected_delivery"],
        "tracking_number": order["tracking_number"],
        "payment_status": order["payment_status"]
    }

def get_order_items(order_id: str) -> dict:
    order = get_order(order_id)
    if not order:
        return {
            "success": False,
            "message": "Order not found."
        }
    return {
        "success": True,
        "order_id": order_id,
        "items": order["items"],
        "total_amount": order["total_amount"],
        "currency": order["currency"]
    }

def get_tracking_history(order_id: str) -> dict:
    order = get_order(order_id)
    if not order:
        return {
            "success": False,
            "message": "Order not found."
        }
    return {
        "success": True,
        "order_id": order_id,
        "tracking_number": order["tracking_number"],
        "history": order["tracking_history"]
    }

def get_return_information(order_id: str) -> dict:
    order = get_order(order_id)
    if not order:
        return {
            "success": False,
            "message": "Order not found."
        }

    if order["status"] == "Delivered":
        eligibility = (
            "The order is delivered. A return request may be "
            "submitted within 7 days after delivery, subject "
            "to the return conditions."
        )
    else:
        eligibility = (
            "The order has not been delivered yet. "
            "The return period starts after delivery."
        )

    return {
        "success": True,
        "order_id": order_id,
        "order_status": order["status"],
        "return_policy": (
            "Demo policy: Return requests can be submitted "
            "within 7 days after delivery. The item must be "
            "unused and have its original packaging."
        ),
        "eligibility": eligibility
    }

TOOL_HANDLERS = {
    "remember_current_order": remember_current_order,
    "get_order_status": get_order_status,
    "get_order_items": get_order_items,
    "get_tracking_history": get_tracking_history,
    "get_return_information": get_return_information
}

def create_order_tool(name: str, description: str) -> dict:
    return {
        "type": "function",
        "name": name,
        "description": description,
        "parameters": {
            "type": "object",
            "properties": {
                "order_id": {
                    "type": "string",
                    "description": "The customer's order ID."
                }
            },

            "required": ["order_id"],
            "additionalProperties": False
        },

        "strict": True
    }

AVAILABLE_TOOLS = [
    create_order_tool(
        "remember_current_order",
        "Save a valid order ID as the current order "
        "when the user provides an order ID without "
        "asking for specific order information."
    ),

    create_order_tool(
        "get_order_status",
        "Get order status, current location, expected "
        "delivery date, tracking number and payment status."
    ),

    create_order_tool(
        "get_order_items",
        "Get the products, quantities and total amount "
        "for an order."
    ),

    create_order_tool(
        "get_tracking_history",
        "Get the complete tracking history of an order."
    ),

    create_order_tool(
        "get_return_information",
        "Get the return policy and return eligibility "
        "information for an order."
    )

]

BASE_INSTRUCTIONS = """
You are a helpful E-commerce Customer Support Agent.
Your job is to assist customers with their orders.
GENERAL RULES:

1. Communicate naturally and politely.
2. Respond in the same language as the user.
3. Understand Bengali and English.
4. Never invent order information.
5. Use tools whenever order-related information is required.
6. Trust the database results returned by the tools.
7. Do not make up tracking updates, payment information
   or delivery dates.

ORDER ID RULES:

1. An order ID can appear anywhere in the user's message.
2. Understand different natural language expressions.
3. For example:
   - My order number is 1234.
   - Order ID: 1234.
   - Please check order 1234.
   - আমার অর্ডার নম্বর ১২৩৪।
   - 1234 নম্বর অর্ডারটির খবর কী?

4. Extract the order ID using your language understanding.
   Do not expect a fixed sentence structure.

5. If the user provides an order ID, use that ID instead
   of the previously selected order.

6. If the user only provides an order ID without asking
   for anything else, use remember_current_order.

7. If the user refers to:
   - my order
   - the order
   - it
   - that order
   - ওই অর্ডার
   - এটা

   then use the current_order_id from application state.
8. Never invent or guess an order ID.
9. If there is no current order ID and the user asks
   about an order without providing its ID, ask for it.

TOOL SELECTION RULES:
1. Order status/location/payment:
   use get_order_status.

2. Products and price:
   use get_order_items.

3. Tracking updates:
   use get_tracking_history.

4. Return-related questions:
   use get_return_information.

5. If a user asks multiple questions requiring different
   tools, call all relevant tools.

6. If a valid new order ID is provided, the tools will
   automatically update the current application state.

7. Do not claim that an order has been cancelled,
   refunded or modified. This demo only reads information.

Remember: Be conversational. Do not sound like a fixed
question-answer chatbot.
"""

def build_instructions() -> str:
    state_data = {
        "current_order_id": agent_state.current_order_id
    }

    return (
        BASE_INSTRUCTIONS
        + "\n\nCURRENT APPLICATION STATE:\n"
        + json.dumps(state_data, ensure_ascii=False)
    )

def execute_tool(
    tool_name: str,
    arguments: dict[str, Any]
) -> dict:

    handler = TOOL_HANDLERS.get(tool_name)

    if handler is None:
        return {
            "success": False,
            "error": f"Unknown tool: {tool_name}"
        }

    try:
        return handler(**arguments)

    except Exception as error:

        return {
            "success": False,
            "error": (
                f"Tool execution failed: "
                f"{type(error).__name__}"
            )
        }

def process_user_request(user_request: str) -> str:
    request_params = {
        "model": "gpt-5.6",
        "instructions": build_instructions(),
        "input": user_request,
        "tools": AVAILABLE_TOOLS,
        "parallel_tool_calls": True
    }

    # Continue the previous conversation if available.
    if agent_state.previous_response_id:
        request_params["previous_response_id"] = (
            agent_state.previous_response_id
        )

    response = client.responses.create(**request_params)

    # -----------------------------------------
    # B. Agentic Tool Calling Loop
    # -----------------------------------------

    for tool_round in range(MAX_TOOL_ROUNDS + 1):
        function_calls = [
            item
            for item in response.output
            if item.type == "function_call"

        ]

        # No more tool calls: Agent has completed its work.
        if not function_calls:
            agent_state.previous_response_id = response.id
            return (
                response.output_text
                or "Sorry, I could not generate a response."
            )

        if tool_round == MAX_TOOL_ROUNDS:
            return (
                "I could not complete the request within "
                "the allowed number of tool rounds."
            )

        # -------------------------------------
        # C. Execute ALL requested tools
        # -------------------------------------

        tool_outputs = []
        for function_call in function_calls:
            tool_name = function_call.name
            try:

                tool_arguments = json.loads(
                    function_call.arguments
                )

                if not isinstance(tool_arguments, dict):
                    raise ValueError("Arguments must be a JSON object.")

                print(f"\n[Tool Called] {tool_name}")
                print("[Arguments]", tool_arguments)

                tool_result = execute_tool(
                    tool_name,
                    tool_arguments
                )

            except Exception as error:

                tool_result = {
                    "success": False,
                    "error": (
                        f"Invalid tool call: "
                        f"{type(error).__name__}"
                    )
                }


            print("[Tool Result]", tool_result)
            tool_outputs.append({
                "type": "function_call_output",
                "call_id": function_call.call_id,
                "output": json.dumps(
                    tool_result,
                    ensure_ascii=False
                )
            })


        # -------------------------------------
        # D. Send Tool Results Back to LLM
        # -------------------------------------

        response = client.responses.create(
            model=MODEL,
            instructions=build_instructions(),
            previous_response_id=response.id,
            input=tool_outputs,
            tools=AVAILABLE_TOOLS,
            parallel_tool_calls=True

        )


    return "Unable to complete the request."
def reset_conversation() -> None:
    agent_state.current_order_id = None
    agent_state.previous_response_id = None
    print("\n[System] Conversation has been reset.")

def main() -> None:
    print("=" * 20)
    print("       ORDER SUPPORT AI AGENT")
    print("=" * 20)
    print("Ask anything about your orders.")
    print("Commands: /reset, /state, /help, /exit")

    while True:
        try:
            user_request = input("\nYou: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break
        if not user_request:
            continue
        command = user_request.lower()
        if command in ["/exit", "exit", "quit"]:
            print("Goodbye!")
            break

        if command == "/reset":
            reset_conversation()
            continue
        if command == "/state":
            print("\nApplication State:")
            print(agent_state)
            continue

        if command == "/help":
            print("""
                Example questions:
                1. My order number is 1234.
                2. Where is my order now?
                3. What products did I order?
                4. Has my payment been completed?
                5. Show me the tracking history.
                6. Can I return my order?
                7. Please check order 5678.
                8. What is the payment status of that order?

                Commands:
                /reset - Start a new conversation
                /state - Show application state
                /help  - Show example questions
                /exit  - Exit the program
                """)
            continue
        try:
            answer = process_user_request(user_request)
            print("\nAgent:", answer)
        except OpenAIError as error:
            print("\n[OpenAI API Error]", error)
        except Exception as error:
            print("\n[Application Error]", error)

if __name__ == "__main__":
    main()