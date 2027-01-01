
import os
import json

from openai import OpenAI
from dotenv import load_dotenv

# ==========================================
# 1. INITIALIZATION
# ==========================================

load_dotenv()

client = OpenAI(
    api_key=os.getenv("OPENAI_API_KEY")
)

MODEL = "gpt-4o-mini"

# ==========================================
# 2. OUR TOOLS
# ==========================================

# Tool 1: Search hotels
def search_hotels(location, max_nightly_budget_bdt):
    print(f"\n[TOOL EXECUTED] Searching hotels in {location}")

    # Simulated hotel database
    hotels = [
        {
            "name": "Hotel Sea Palace",
            "location": "Cox's Bazar",
            "price_per_night": 4500,
            "rating": 4.2
        },
        {
            "name": "Hotel Ocean Paradise",
            "location": "Cox's Bazar",
            "price_per_night": 6500,
            "rating": 4.6
        },
        {
            "name": "Hotel Sea Crown",
            "location": "Cox's Bazar",
            "price_per_night": 3500,
            "rating": 3.9
        }
    ]

    results = [
        hotel for hotel in hotels
        if hotel["location"].lower() == location.lower()
        and hotel["price_per_night"] <= max_nightly_budget_bdt
    ]

    return {
        "location": location,
        "hotels_found": results
    }

# Tool 2: Check weather
def check_weather(location, days):

    print(f"\n[TOOL EXECUTED] Checking weather for {location}")

    # Simulated weather data
    forecast = [
        {"day": 1, "condition": "Sunny", "temperature": "29°C"},
        {"day": 2, "condition": "Cloudy", "temperature": "27°C"},
        {"day": 3, "condition": "Light Rain", "temperature": "26°C"}
    ]

    return {
        "location": location,
        "forecast": forecast[:days],
        "source": "Simulated demo data"
    }

# Tool 3: Create itinerary
def create_itinerary(hotel_name, weather_summary, days):

    print("\n[TOOL EXECUTED] Creating travel itinerary")

    itinerary = {
        "hotel": hotel_name,
        "duration": f"{days} days",
        "daily_plan": []
    }

    for day in range(1, days + 1):

        if day == 1:
            activities = [
                "Arrive at Cox's Bazar",
                "Check in at hotel",
                "Visit Laboni Beach"
            ]

        elif day == 2:
            activities = [
                "Enjoy breakfast",
                "Visit Himchari",
                "Explore Inani Beach"
            ]

        else:
            activities = [
                "Visit local attractions",
                "Explore local markets",
                "Check out and prepare for departure"
            ]

        itinerary["daily_plan"].append({
            "day": day,
            "activities": activities
        })

    return itinerary


# ==========================================
# 3. TOOL DEFINITIONS FOR THE LLM
# ==========================================

tools = [

    {
        "type": "function",
        "name": "search_hotels",
        "description": (
            "Search hotels in a location within "
            "a maximum nightly budget."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "location": {
                    "type": "string"
                },
                "max_nightly_budget_bdt": {
                    "type": "integer"
                }
            },
            "required": [
                "location",
                "max_nightly_budget_bdt"
            ],
            "additionalProperties": False
        }
    },

    {
        "type": "function",
        "name": "check_weather",
        "description": (
            "Check the weather forecast for a location "
            "for a specified number of days."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "location": {
                    "type": "string"
                },
                "days": {
                    "type": "integer"
                }
            },
            "required": [
                "location",
                "days"
            ],
            "additionalProperties": False
        }
    },

    {
        "type": "function",
        "name": "create_itinerary",
        "description": (
            "Create a travel itinerary using the selected "
            "hotel and available weather information. "
            "Call this after gathering the required information."
        ),
        "parameters": {
            "type": "object",
            "properties": {
                "hotel_name": {
                    "type": "string"
                },
                "weather_summary": {
                    "type": "string"
                },
                "days": {
                    "type": "integer"
                }
            },
            "required": [
                "hotel_name",
                "weather_summary",
                "days"
            ],
            "additionalProperties": False
        }
    }
]


# ==========================================
# 4. TOOL EXECUTION HANDLER
# ==========================================

def execute_tool(tool_name, arguments):

    if tool_name == "search_hotels":
        return search_hotels(**arguments)

    elif tool_name == "check_weather":
        return check_weather(**arguments)

    elif tool_name == "create_itinerary":
        return create_itinerary(**arguments)

    else:
        return {
            "error": f"Unknown tool: {tool_name}"
        }


# ==========================================
# 5. AGENT LOOP
# ==========================================

def run_agent(user_request):

    print("\nUSER:", user_request)

    # instructions = """
    # You are an intelligent travel planning agent.
    # Your job is to prepare a travel plan using the available tools.
    # Follow these rules:

    # 1. Understand the user's travel requirements.
    # 2. Search for suitable hotels.
    # 3. Examine the hotel results and select a suitable hotel.
    # 4. Check the weather forecast.
    # 5. Examine the weather results.
    # 6. Create an itinerary using the selected hotel
    #    and weather information.
    # 7. Do not invent hotel or weather information.
    # 8. Use the tools for hotel searches, weather checks,
    #    and itinerary creation.
    # 9. If a tool returns no suitable results, explain
    #    the problem instead of inventing a solution.
    # 10. Once the task is completed, provide a final
    #     response to the user.

    # Do not reveal private internal reasoning.
    # You may provide short descriptions of actions taken.
    # """

    instructions = """
    You are an intelligent travel planning agent.

    Follow the ReAct pattern.

    For every decision, follow these steps:

    1. REASON:
    Identify what information or action is needed next.
    Provide a short decision summary.

    2. ACT:
    Select an appropriate tool from the available tools.
    Provide the required arguments.

    3. OBSERVE:
    Examine the tool execution result.

    4. REPEAT:
    Decide whether another action is necessary.

    5. FINAL ANSWER:
    Once the user's goal is achieved, provide the final response.

    Rules:
    - Never invent hotel or weather information.
    - Must be within budget constraints.
    - Use tool results when making decisions.
    - Do not call a tool unnecessarily.
    - If no suitable hotel is found, explain the problem.
    - Do not reveal private internal reasoning.
    - Provide concise decision summaries, not private chain-of-thought.
    """    

    # Initial user input
    input_items = [
        {
            "role": "user",
            "content": user_request
        }
    ]

    max_iterations = 10

    # The actual agent loop
    for iteration in range(max_iterations):

        print(f"\n========== ITERATION {iteration + 1} ==========")
        # Ask the LLM what to do next
        response = client.responses.create(
            model=MODEL,
            instructions=instructions,
            input=input_items,
            tools=tools,
            tool_choice="auto",
            parallel_tool_calls=False
        )

        # Preserve the model response in the conversation
        input_items += response.output

        # Identify function calls
        function_calls = [
            item for item in response.output
            if item.type == "function_call"
        ]

        # No function call means the model has finished
        if not function_calls:
            print("\n[AGENT COMPLETED]")
            print("\nFINAL RESPONSE:")
            print(response.output_text)
            return response.output_text

        # Execute requested tools
        for function_call in function_calls:
            tool_name = function_call.name
            arguments = json.loads(
                function_call.arguments
            )

            print(f"\n[AGENT DECISION] {tool_name}")
            print("[ARGUMENTS]", arguments)

            try:
                result = execute_tool(
                    tool_name,
                    arguments
                )

            except Exception as error:
                result = {
                    "error": str(error)
                }

            print("[OBSERVATION]", result)

            # Send the tool result back to the model
            input_items.append({
                "type": "function_call_output",
                "call_id": function_call.call_id,
                "output": json.dumps(result)
            })

    print("\n[STOPPED] Maximum iterations reached.")
    return "The agent could not complete the task within the iteration limit."

# ==========================================
# 6. RUN THE AGENT
# ==========================================

if __name__ == "__main__":

    user_request = """
    I am planning a 3-day trip to Cox's Bazar.
    My maximum hotel budget is 1000 BDT per night.
    Please find a suitable hotel, check the weather,
    and prepare a travel itinerary.
    """
    run_agent(user_request)
