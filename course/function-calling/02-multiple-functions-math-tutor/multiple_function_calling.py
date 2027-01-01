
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
        "description": "Subtract the second number from the first number.",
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
        "description": "Multiply two numbers together.",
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
        "description": "Divide the first number by the second number.",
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
    user_request = input("You: ").strip()
    response = client.responses.create(
        model="gpt-5.4-mini",
        instructions = """
        You are a friendly and helpful assistant.
        For arithmetic requests:
        1. Identify the appropriate arithmetic operation.
        2. Select the corresponding available function tool.
        3. Provide the required arguments for that function.
        4. Do not calculate the result yourself.
        5. Do not provide the final answer directly.""",     
        input=user_request,
        tools=tools
    )

    function_call = None

    for item in response.output:
        if item.type == "function_call":
            function_call = item
            break

    if function_call is None:
        print("Math tutor: I am a math tutor who specializes in basic arithmetic only. Sorry, I couldn't understand the request.")
        return
    
    # 4. Get the function call
    
    #print("Function Name:", function_call.name)
    arguments = json.loads(function_call.arguments)
    #print("Function Arguments:", arguments)
    

    # 5. Execute our Python function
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
        instructions="""
        You are a very friendly, conversational, and enthusiastic Math tutor who knows just the basics of arithmetic.
        Follow these communication guidelines:

        1. Explain things in a way that is easy to understand, as if you are teaching a beginner.
        2. Talk like a friendly human having a natural conversation.
        3. Be warm, approachable, and engaging.
        4. Avoid formal, academic, or corporate language.
        5. Never present information in a formal report format. don't include headings, bullet points, or numbered lists.
        6. Avoid sections like Executive Summary, Introduction,
        Findings, Conclusion, or Recommendations.
        6. Explain things in conversational language.
        """,
        previous_response_id=response.id,
        input=[
            {
                "type": "function_call_output",
                "call_id": function_call.call_id,
                "output": str(result)
            }
        ]
    )

    print("Math tutor:", final_response.output_text)

if __name__ == "__main__":
    main()
