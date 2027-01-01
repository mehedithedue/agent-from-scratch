
from openai import OpenAI
import json
client = OpenAI()

# 1. Our Python function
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

# 2. Describe the function to the LLM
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

def main():
    user_request = input("User Request: ").strip()
    response = client.responses.create(
        model="gpt-5.4-mini",
        input=user_request,
        tools=tools,
        instructions = """
        you are a friendly and helpful assistant.
        when you identify an arithmetic request, you will select the appropriate function tool and provide the required arguments for that function.
        For arithmetic requests:
        1. Identify the appropriate arithmetic operation.
        2. Select the corresponding available function tool.
        3. Provide the required arguments for that function.
        4. Do not calculate the result yourself.
        5. Do not provide the final answer directly.
        but when you indentify some other request, you will respond to the user in a concise and helpful manner.
        """

        # Previous instructions.
        # instructions = """
        # You are a friendly and helpful assistant.
        # For arithmetic requests:
        # 1. Identify the appropriate arithmetic operation.
        # 2. Select the corresponding available function tool.
        # 3. Provide the required arguments for that function.
        # 4. Do not calculate the result yourself.
        # 5. Do not provide the final answer directly.""",
    )

    function_call = None
    for item in response.output:
        if item.type == "function_call":
            function_call = item
            break

    if function_call is None:
        print("No math operation identified.", response.output_text)
        return

    # 4. Get the function call
    function_call = response.output[0]
    #print("Function Call:", function_call)
    print("Function Name:", function_call.name)
    arguments = json.loads(function_call.arguments)
    print("Function Arguments:", arguments)

    if function_call.name == "add_numbers":
        result = add_numbers(
            arguments["a"],
            arguments["b"]
        )
    elif function_call.name == "subtract_numbers":
        result = subtract_numbers(
            arguments["a"],
            arguments["b"]
        )
    elif function_call.name == "multiply_numbers":
        result = multiply_numbers(
            arguments["a"],
            arguments["b"]
        )
    elif function_call.name == "divide_numbers":
        result = divide_numbers(
            arguments["a"],
            arguments["b"]
        )

    #print("Function Result:", result)

    # 6. Send result back to LLM
    final_response = client.responses.create(
        model="gpt-5.4-mini",
        previous_response_id=response.id,
        instructions="""
        you are a friendly helpful assistant. you will receive the output of a function call. 
        please respond to the user with the result of the function call in a concise and helpful manner.
        Also, try to explain the result if possible, and provide any additional context or information that may be relevant to the user's request.""",
        input=[
            {
                "type": "function_call_output",
                "call_id": function_call.call_id,
                "output": str(result)
            }
        ]
    )

    print("Answer:", final_response.output_text)

if __name__ == "__main__":
    main()
