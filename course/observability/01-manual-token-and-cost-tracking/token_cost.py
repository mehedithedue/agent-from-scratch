import json
from openai import OpenAI

import json
import time
from datetime import datetime

# Pricing is in USD per 1 million tokens.
MODEL_PRICING = {
    "gpt-5.6-luna": {
        "input": 0.20,
        "cached_input": 0.02,
        "output": 1.20
    }
}

# Store usage records for the current application session.
TOKEN_USAGE_LOG = []

def track_token_usage(response, agent_name: str, model: str):
    """
    Track token usage and calculate cost for one LLM call.
    """
    usage = response.usage
    if usage is None:
        print("Token usage information is unavailable.")
        return None

    input_tokens = usage.input_tokens
    output_tokens = usage.output_tokens
    total_tokens = usage.total_tokens

    # Cached input tokens, if reported by the API.
    cached_input_tokens = 0

    if usage.input_tokens_details:
        cached_input_tokens = (
            usage.input_tokens_details.cached_tokens or 0
        )

    # Non-cached input tokens.
    regular_input_tokens = input_tokens - cached_input_tokens
    # Get pricing for the model.
    pricing = MODEL_PRICING.get(model)

    if pricing is None:
        raise ValueError(
            f"Pricing configuration missing for model: {model}"
        )

    # Calculate costs.
    input_cost = (
        regular_input_tokens
        * pricing["input"]
        / 1_000_000
    )

    cached_input_cost = (
        cached_input_tokens
        * pricing["cached_input"]
        / 1_000_000
    )

    output_cost = (
        output_tokens
        * pricing["output"]
        / 1_000_000
    )

    total_cost = (
        input_cost
        + cached_input_cost
        + output_cost
    )

    # Create usage record.
    usage_record = {
        "timestamp": datetime.now().isoformat(),
        "agent": agent_name,
        "model": model,
        "input_tokens": input_tokens,
        "cached_input_tokens": cached_input_tokens,
        "output_tokens": output_tokens,
        "total_tokens": total_tokens,
        "input_cost_usd": round(
            input_cost + cached_input_cost, 8
        ),
        "output_cost_usd": round(output_cost, 8),
        "total_cost_usd": round(total_cost, 8)
    }
    return usage_record

client = OpenAI()
MODEL = "gpt-5.6-luna"

def writing_agent(task: str) -> str:
    """
    Specialist Agent for writing-related tasks.
    """
    start_time = time.perf_counter()
    response = client.responses.create(
        model=MODEL,
        instructions="""
        You are a Writing Specialist Agent.
        Your responsibilities include:
        - Rewriting text
        - Improving clarity
        - Correcting grammar
        - Improving professional communication
        Complete the assigned task directly.
        Return only the result.
        """,
        input=task
    )
    usage_record = track_token_usage(response=response, agent_name="writing_agent", model=MODEL)
    execution_time = time.perf_counter() - start_time
    if usage_record:
        usage_record["execution_time_seconds"] = round(
            execution_time, 3
        )

    print("\n--- Token usages in writing agent ---")
    print(json.dumps(usage_record, indent=4))    
    return response.output_text

def coding_agent(task: str) -> str:
    """
    Coding Specialist Agent with token and cost tracking.
    """
    start_time = time.perf_counter()
    response = client.responses.create(
        model=MODEL,
        instructions="""
        You are a Coding Specialist Agent.
        Your responsibilities include:
        - Writing code with proper syntax and structure
        - Debugging and fixing code errors
        - Answering programming questions
        - Explaining code
        - Identifying programming errors
        - Suggesting code improvements
        Provide technically accurate and clear answers.
        Include code examples when useful.
        """,
        input=task
    )
    usage_record = track_token_usage(response=response, agent_name="coding_agent", model=MODEL)
    execution_time = time.perf_counter() - start_time
    if usage_record:
        usage_record["execution_time_seconds"] = round(
            execution_time, 3
        )

    print("\n--- Token usages in coding agent ---")
    print(json.dumps(usage_record, indent=4))

    return response.output_text

def analysis_agent(task: str) -> str:
    """
    Specialist Agent for analytical tasks.
    """
    start_time = time.perf_counter()
    response = client.responses.create(
        model=MODEL,
        instructions="""
        You are an Analysis Specialist Agent.
        Your responsibilities include:
        - Analyzing information
        - Identifying patterns
        - Comparing alternatives
        - Explaining findings
        - Providing evidence-based recommendations
        Do not invent data that was not provided.
        Clearly identify assumptions when necessary.
        """,
        input=task
    )
    usage_record = track_token_usage(response=response, agent_name="analysis_agent", model=MODEL)
    execution_time = time.perf_counter() - start_time
    if usage_record:
        usage_record["execution_time_seconds"] = round(
            execution_time, 3
        )
    print("\n--- Token usages in analysis agent ---")
    print(json.dumps(usage_record, indent=4))
    return response.output_text

available_agents = {
    "writing_agent": writing_agent,
    "coding_agent": coding_agent,
    "analysis_agent": analysis_agent
}

agents = available_agents

def supervisor_agent(user_request: str) -> dict:
    """
    Understand the user's request and select
    the most appropriate Specialist Agent.
    """
    response = client.responses.create(
        model=MODEL,
        input=[
            {
                "role": "developer",
                "content": """
                You are a Supervisor Agent.

                Your responsibility is to route user requests
                to the most appropriate Specialist Agent.

                Available agents:

                1. writing_agent
                   For rewriting, grammar correction,
                   professional communication and writing.

                2. coding_agent
                   For programming, debugging,
                   code explanations and technical coding tasks.

                3. analysis_agent
                   For analyzing information, comparing options,
                   identifying patterns and recommendations.

                4. none
                   Use this when the request does not fit
                   any of the available specialist agents.

                Select exactly one agent.

                The task field must contain the task that
                should be assigned to the selected agent.

                Do not perform the specialist's task yourself.
                Return only the structured decision.
                """
            },
            {
                "role": "user",
                "content": user_request
            }
        ],

        text={
            "format": {
                "type": "json_schema",
                "name": "supervisor_decision",
                "strict": True,

                "schema": {
                    "type": "object",

                    "properties": {
                        "agent": {
                            "type": "string",
                            "enum": [
                                "writing_agent",
                                "coding_agent",
                                "analysis_agent",
                                "none"
                            ]
                        },

                        "reason": {
                            "type": "string"
                        },

                        "task": {
                            "type": "string"
                        }
                    },

                    "required": [
                        "agent",
                        "reason",
                        "task"
                    ],

                    "additionalProperties": False
                }
            }
        }
    )

    return json.loads(response.output_text)

# ============================================
# AGENT ORCHESTRATION
# ============================================
def run_multi_agent_system(user_request: str) -> str:
    """
    Coordinates the Supervisor and Specialist Agents.
    """
    # ----------------------------------------
    # Step 1: Supervisor makes a decision
    # ----------------------------------------
    decision = supervisor_agent(user_request)
    print("\n--- SUPERVISOR DECISION ---")

    print(
        json.dumps(
            decision,
            indent=4
        )
    )

    agent_name = decision["agent"]
    task = decision["task"]

    # ----------------------------------------
    # Step 2: Validate the decision
    # ----------------------------------------
    if agent_name == "none":
        return (
            "I couldn't identify an appropriate specialist "
            "for this request."
        )

    if agent_name not in agents:
        return "The selected agent is not available."

    if not task.strip():
        return "The Supervisor did not provide a task."

    # ----------------------------------------
    # Step 3: Select the Specialist Agent
    # ----------------------------------------

    specialist = agents[agent_name]
    print(f"\nSelected Agent: {agent_name}")

    # ----------------------------------------
    # Step 4: Execute the Specialist Agent
    # ----------------------------------------
    specialist_result = specialist(task)
    print("\n--- SPECIALIST RESULT ---")
    print(specialist_result)
    return specialist_result

def main():
    print("=== Multi-Agent System ===")
    print("Type 'exit' or 'quit' to stop the application.")

    # Keep accepting new requests until the user chooses to exit.
    while True:
        try:
            user_request = input("\nWhat would you like help with? ").strip()

            # Exit condition
            if user_request.lower() in {"exit", "quit"}:
                print("\nExiting Multi-Agent System. Goodbye!")
                break

            # Ignore empty input and ask again.
            if not user_request:
                print("Please enter a request.")
                continue

            result = run_multi_agent_system(user_request)

            print("\n--- Final Response ---")
            print(result)

        except KeyboardInterrupt:
            print("\n\nApplication interrupted. Goodbye!")
            break

if __name__ == "__main__":
    main()