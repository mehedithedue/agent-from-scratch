
from openai import OpenAI
import json
client = OpenAI()

# 1. Our Python function
def add_numbers(a, b):
    return a + b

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
    }
]

def main():
    user_request = "What is 25 + 30?"
    response = client.responses.create(
        model="gpt-5.4-mini",
        input=user_request,
        tools=tools
    )

    # 4. Get the function call
    function_call = response.output[0]
    print("Function Call:", function_call)
    print("Function Name:", function_call.name)
    arguments = json.loads(function_call.arguments)
    print("Function Arguments:", arguments)

    
    # 5. Execute our Python function
    result = add_numbers(
        arguments["a"],
        arguments["b"]
    )

    print("Function Result:", result)

    # 6. Send result back to LLM
    final_response = client.responses.create(
        model="gpt-5.4-mini",
        previous_response_id=response.id,
        input=[
            {
                "type": "function_call_output",
                "call_id": function_call.call_id,
                "output": str(result)
            }
        ]
    )

    print("LLM Response:", final_response.output_text)

if __name__ == "__main__":
    main()
