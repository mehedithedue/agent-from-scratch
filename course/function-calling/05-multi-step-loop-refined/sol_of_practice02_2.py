
from openai import OpenAI
import json
client = OpenAI()

# 1. Python functions for four basic arithmetic operations
def add_numbers(a, b):
    return a + b
def subtract_numbers(a, b):
    return a - b
def multiply_numbers(a, b):
    return a * b
def divide_numbers(a, b):
    if b == 0:
        return "Error: Division by zero is not allowed."
    return a / b

# 2. Describe all functions to the LLM
tools = [
    {
        "type": "function",
        "name": "add_numbers",
        "description": "Add two numbers together.",
        "parameters": {
            "type": "object",
            "properties": {
                "a": {"type": "number"},
                "b": {"type": "number"}
            },
            "required": ["a", "b"],
            "additionalProperties": False
        },
        "strict": True
    },
    {
        "type": "function",
        "name": "subtract_numbers",
        "description": "Subtract second number from the first number.",
        "parameters": {
            "type": "object",
            "properties": {
                "a": {"type": "number"},
                "b": {"type": "number"}
            },
            "required": ["a", "b"],
            "additionalProperties": False
        },
        "strict": True
    },
    {
        "type": "function",
        "name": "multiply_numbers",
        "description": "Multiply two numbers.",
        "parameters": {
            "type": "object",
            "properties": {
                "a": {"type": "number"},
                "b": {"type": "number"}
            },
            "required": ["a", "b"],
            "additionalProperties": False
        },
        "strict": True
    },
    {
        "type": "function",
        "name": "divide_numbers",
        "description": "Divide first number by second number.",
        "parameters": {
            "type": "object",
            "properties": {
                "a": {"type": "number"},
                "b": {"type": "number"}
            },
            "required": ["a", "b"],
            "additionalProperties": False
        },
        "strict": True
    }
]

# Map function names to Python functions
available_functions = {
    "add_numbers": add_numbers,
    "subtract_numbers": subtract_numbers,
    "multiply_numbers": multiply_numbers,
    "divide_numbers": divide_numbers
}

INSTRUCTIONS = """
    You are a friendly, helpful, and conversational assistant.

    For arithmetic requests:
    1. Identify the required arithmetic operations.
    2. Select the appropriate function tools.
    3. Provide the required arguments.
    4. Never calculate arithmetic results yourself.
    5. Never provide a final arithmetic answer without executing
    the corresponding Python functions.

    For multiple arithmetic operations:
    1. Identify the correct order of operations.
    2. If an operation depends on a previous result, call the
    required function and wait for its result.
    3. Use the returned result as an argument for the next function.
    4. Continue until all required operations are completed.

    After all required operations are completed:
    1. Provide a clear and friendly conversational response.
    2. Present the final result prominently.
    3. Briefly explain the calculation in natural language.
    4. Use the actual results returned by Python functions.
    5. Do not expose internal function calls or technical details.
    6. Do not calculate or guess any result yourself.
    7. If an operation fails, explain the error clearly.

    For non-arithmetic requests:
    - Respond conversationally and helpfully.
    - Do not unnecessarily call arithmetic tools.
    """


def main():
    user_request = input("Ask for any arithmetic operation: ").strip()
    # 1. Initial LLM request
    # "What is the result of 12 + 3? If I then multiply that result by 31, what will be the final result?"

    response = client.responses.create(
        model="gpt-5.4-mini",
        input=user_request,
        instructions=INSTRUCTIONS,
        tools=tools,
        parallel_tool_calls=False
    )

    # 2. Continue until the LLM produces a final response
    while True:
        function_call = None
        for item in response.output:
            print("\nItem Type:", item.type)
            if item.type == "function_call":
                function_call = item

        if function_call:
            print("\nFunction Name:", function_call)

        # No function calls: we have a conversational/final response
        if not function_call:
            print("\nAssistant:", response.output_text)
            break

        function_outputs = []
        # 3. Execute each requested function
        if function_call:
            function_name = function_call.name
            arguments = json.loads(function_call.arguments)
            print("\nFunction Name:", function_name)
            print("Function Arguments:", arguments)
            if function_name not in available_functions:
                result = f"Error: Unknown function {function_name}"
            else:
                try:
                    # Execute the actual Python function
                    result = available_functions[function_name](**arguments)
                except Exception as e:
                    result = f"Error executing function: {str(e)}"

            print("Function Result:", result)
            # 4. Prepare the function output
            function_outputs.append({
                "type": "function_call_output",
                "call_id": function_call.call_id,
                "output": str(result)
            })

        # 5. Send function results back to the LLM
        response = client.responses.create(
            model="gpt-5.4-mini",
            previous_response_id=response.id,
            instructions= INSTRUCTIONS,
            tools=tools,
            input=function_outputs,
            parallel_tool_calls=False
        )

if __name__ == "__main__":
    main()

