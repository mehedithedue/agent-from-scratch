import json
import os

try:
    from dotenv import load_dotenv
    load_dotenv()  # Load credentials from a local .env file, when available.
except ImportError:
    # Environment variables can also be configured directly in the shell.
    pass

from langfuse import get_client, observe
from langfuse.openai import OpenAI


MODEL = os.getenv("OPENAI_MODEL", "gpt-5.6-luna")

# The Langfuse-wrapped OpenAI client automatically creates a Generation
# observation for each Responses API call. Do not use the regular OpenAI
# client here, otherwise those LLM calls will not be instrumented automatically.
client = OpenAI()
langfuse = get_client()


def validate_environment() -> None:
    """Fail early with a clear message when required credentials are absent."""
    required_variables = (
        "OPENAI_API_KEY",
        "LANGFUSE_PUBLIC_KEY",
        "LANGFUSE_SECRET_KEY",
    )
    missing = [name for name in required_variables if not os.getenv(name)]

    if missing:
        missing_text = ", ".join(missing)
        raise EnvironmentError(
            "Missing required environment variable(s): "
            f"{missing_text}. Configure them before running this application."
        )


@observe(name="writing_agent", as_type="agent")
def writing_agent(task: str) -> str:
    """Specialist agent for writing-related tasks."""
    response = client.responses.create(
        model=MODEL,
        name="writing_agent_llm_call",
        metadata={"agent": "writing_agent", "component": "specialist"},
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
        input=task,
    )

    return response.output_text


@observe(name="coding_agent", as_type="agent")
def coding_agent(task: str) -> str:
    """Specialist agent for coding-related tasks."""
    response = client.responses.create(
        model=MODEL,
        name="coding_agent_llm_call",
        metadata={"agent": "coding_agent", "component": "specialist"},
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
        input=task,
    )

    return response.output_text


@observe(name="analysis_agent", as_type="agent")
def analysis_agent(task: str) -> str:
    """Specialist agent for analytical tasks."""
    response = client.responses.create(
        model=MODEL,
        name="analysis_agent_llm_call",
        metadata={"agent": "analysis_agent", "component": "specialist"},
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
        input=task,
    )

    return response.output_text


available_agents = {
    "writing_agent": writing_agent,
    "coding_agent": coding_agent,
    "analysis_agent": analysis_agent,
}


@observe(name="supervisor_agent", as_type="agent")
def supervisor_agent(user_request: str) -> dict:
    """Choose the most appropriate specialist agent for a user request."""
    response = client.responses.create(
        model=MODEL,
        name="supervisor_llm_call",
        metadata={"agent": "supervisor_agent", "component": "supervisor"},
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
                """,
            },
            {
                "role": "user",
                "content": user_request,
            },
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
                                "none",
                            ],
                        },
                        "reason": {"type": "string"},
                        "task": {"type": "string"},
                    },
                    "required": ["agent", "reason", "task"],
                    "additionalProperties": False,
                },
            }
        },
    )

    return json.loads(response.output_text)


# This is the root observation for one user request. The supervisor and
# specialist observations, including their OpenAI Generations, become children
# of this trace automatically through Langfuse's observation context.
@observe(name="multi_agent_request", as_type="agent")
def run_multi_agent_system(user_request: str) -> str:
    """Coordinate the supervisor and the selected specialist agent."""
    decision = supervisor_agent(user_request)

    print("\n--- SUPERVISOR DECISION ---")
    print(json.dumps(decision, indent=4))

    agent_name = decision["agent"]
    task = decision["task"]

    if agent_name == "none":
        return (
            "I couldn't identify an appropriate specialist "
            "for this request."
        )

    if agent_name not in available_agents:
        return "The selected agent is not available."

    if not task.strip():
        return "The Supervisor did not provide a task."

    specialist = available_agents[agent_name]
    print(f"\nSelected Agent: {agent_name}")

    specialist_result = specialist(task)

    print("\n--- SPECIALIST RESULT ---")
    print(specialist_result)

    return specialist_result


def main() -> None:
    validate_environment()
    print("=== Multi-Agent System with Langfuse Observability ===")
    print("Type 'exit' or 'quit' to stop the application.")
    print(f"Model: {MODEL}")

    try:
        while True:
            try:
                user_request = input("\nWhat would you like help with? ").strip()

                if user_request.lower() in {"exit", "quit"}:
                    print("\nExiting Multi-Agent System. Goodbye!")
                    break

                if not user_request:
                    print("Please enter a request.")
                    continue

                result = run_multi_agent_system(user_request)

                print("\n--- Final Response ---")
                print(result)

            except KeyboardInterrupt:
                print("\n\nApplication interrupted. Goodbye!")
                break
    finally:
        # Langfuse batches events in the background. Flush before the CLI exits
        # so the final trace is not lost when the process shuts down.
        langfuse.flush()
        print("\nLangfuse observations flushed.")


if __name__ == "__main__":
    main()
