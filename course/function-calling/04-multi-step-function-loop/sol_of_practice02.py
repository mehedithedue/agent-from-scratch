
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
        "description": "Divide two numbers.",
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
You are a friendly and helpful assistant.

For arithmetic requests:
1. Identify the required arithmetic operations.
2. Select the appropriate function tools.
3. Provide the required arguments.
4. Never calculate arithmetic results yourself.
5. Never provide a final arithmetic answer without executing
   the corresponding Python functions.

For multiple arithmetic operations:
- Identify the correct order of operations.
- If an operation depends on a previous result, call the
  first function and wait for its result.
- Use the returned result as an argument for the next function.
- Continue until all operations are completed.

For non-arithmetic requests:
- Respond conversationally and helpfully.
- Do not unnecessarily call arithmetic tools.
"""

def main():
    user_request = input("User Request: ").strip()
    # 1. Initial LLM request
    response = client.responses.create(
        model="gpt-5.4-mini",
        input=user_request,
        instructions=INSTRUCTIONS,
        tools=tools,
        parallel_tool_calls=False
    )

    # 2. Continue until the LLM produces a final response
    while True:
        # Identify function calls
        function_calls = [
            item for item in response.output
            if item.type == "function_call"
        ]
        # No function calls: we have a conversational/final response
        if not function_calls:
            print("\nAssistant:", response.output_text)
            break

        function_outputs = []
        # 3. Execute each requested function
        for function_call in function_calls:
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
            instructions="""you are a friendly and helpful assistant. Continue the conversation based on the function outputs provided.""",
            tools=tools,
            input=function_outputs,
            parallel_tool_calls=False
        )

if __name__ == "__main__":
    main()

