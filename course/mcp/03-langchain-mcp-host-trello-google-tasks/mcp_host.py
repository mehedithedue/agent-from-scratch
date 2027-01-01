import os
import asyncio

from datetime import datetime, timedelta, time, timezone
from zoneinfo import ZoneInfo

from fastmcp import Client
from langchain.agents import create_agent
from langchain.mcp import MCPAdapter
from langchain.tools import tool
from langchain_openai import ChatOpenAI

from google_auth_oauthlib.flow import InstalledAppFlow
from googleapiclient.discovery import build

# ==========================================
# 1. CONFIGURATION
# ==========================================

TRELLO_MCP_URL = "https://mcp.trello.com/v1"
GOOGLE_CREDENTIALS = "credentials.json"
SCOPES = [
    "https://www.googleapis.com/auth/tasks"
]

TIMEZONE = ZoneInfo("Asia/Dhaka")
# Bangladesh default working days:
# Sunday, Monday, Tuesday, Wednesday, Thursday
WORKING_WEEKDAYS = {6, 0, 1, 2, 3}

WORK_START = time(9, 0)
TASK_DURATION = 60  # Minutes

MAX_TASKS = 5

# ==========================================
# 2. CALCULATE NEXT FIVE WORKING DAYS
# ==========================================

def get_next_working_days(count=5):
    dates = []
    current_date = datetime.now(TIMEZONE).date()
    while len(dates) < count:
        current_date += timedelta(days=1)
        if current_date.weekday() in WORKING_WEEKDAYS:
            dates.append(current_date)
    return dates

WORK_DATES = get_next_working_days()

# ==========================================
# 3. GOOGLE TASKS AUTHENTICATION
# ==========================================
def get_google_tasks_service():
    if not os.path.exists(GOOGLE_CREDENTIALS):
        raise FileNotFoundError(
            "credentials.json not found!"
        )
    flow = InstalledAppFlow.from_client_secrets_file(
        GOOGLE_CREDENTIALS,
        SCOPES
    )
    # Opens browser for Google authorization.
    # Token remains in memory; no token.json is created.
    credentials = flow.run_local_server(port=0)
    service = build(
        "tasks",
        "v1",
        credentials=credentials,
        cache_discovery=False
    )
    return service

# =========================================
# 4. GOOGLE TASKS TOOL
# ==========================================
google_tasks_service = get_google_tasks_service()
created_days = set()
created_cards = set()

@tool
def create_google_task(
    title: str,
    description: str,
    trello_card_id: str,
    trello_card_url: str,
    workday_number: int
) -> str:
    """
    Create a Google Task from a Trello card.
    workday_number:
        1 = First upcoming working day
        2 = Second upcoming working day
        ...
        5 = Fifth upcoming working day

    Only one task is allowed per working day.
    """
    if not 1 <= workday_number <= MAX_TASKS:
        return "ERROR: Invalid workday number."

    if workday_number in created_days:
        return "ERROR: This working day is already assigned."

    if trello_card_id in created_cards:
        return "ERROR: This Trello card was already scheduled."

    if len(created_days) >= MAX_TASKS:
        return "ERROR: Maximum five tasks allowed."

    # Get scheduled date
    scheduled_date = WORK_DATES[workday_number - 1]

    # Calculate suggested working-hour slot
    start_datetime = datetime.combine(
        scheduled_date,
        WORK_START
    )

    end_datetime = start_datetime + timedelta(
        minutes=TASK_DURATION
    )

    suggested_slot = (
        f"{start_datetime.strftime('%I:%M %p')} - "
        f"{end_datetime.strftime('%I:%M %p')}"
    )

    # Google Tasks only stores the date, not the time.
    due_date = (
        f"{scheduled_date.isoformat()}T00:00:00.000Z"
    )

    notes = f"""
Trello Task Description:
{description[:4000]}

Suggested Working Slot:
{suggested_slot} (Asia/Dhaka)

Source: Trello
Trello Card ID: {trello_card_id}
Trello URL: {trello_card_url}
"""
    task_body = {
        "title": title,
        "notes": notes,
        "due": due_date
    }

    # Create Google Task
    created_task = (
        google_tasks_service
        .tasks()
        .insert(
            tasklist="@default",
            body=task_body
        )
        .execute()
    )

    created_days.add(workday_number)
    created_cards.add(trello_card_id)

    return (
        f"SUCCESS: {title}\n"
        f"Date: {scheduled_date}\n"
        f"Suggested time: {suggested_slot}\n"
        f"Google Task ID: {created_task['id']}"
    )

# ==========================================
# 5. LANGCHAIN AGENT INSTRUCTIONS
# ==========================================

SYSTEM_PROMPT = """
You are an intelligent Trello Task Planning Assistant.

Your job is to select important tasks from Trello
and schedule them in Google Tasks.

FOLLOW THESE RULES:

1. Discover the available Trello boards.

2. Read active Trello cards using available
   read-only MCP tools.

3. Never modify Trello data.
   Do not create, update, move, or archive cards.

4. Exclude completed and archived cards.

5. Select exactly FIVE important tasks.

6. Rank tasks using these criteria:

   - Overdue tasks get higher priority.
   - Tasks with approaching due dates get priority.
   - High, Urgent, Critical labels indicate priority.
   - Consider task descriptions and business impact.

7. Schedule the highest priority task first.

8. Use create_google_task for each selected card.

9. Assign one unique workday_number to each task:
   1, 2, 3, 4, 5.

10. Use the actual Trello card information:
    - Title
    - Description
    - Card ID
    - Card URL

11. Do not invent task information.

12. Do not call the Google Task creation tool
    more than five times.

13. If fewer than five eligible tasks exist,
    schedule the available ones and explain why.

14. After completing the operation, show a report
    of the scheduled tasks, dates and working slots.

IMPORTANT:
Never claim a task has been created unless the
Google Task tool returns SUCCESS.
"""


# ==========================================
# 6. MAIN APPLICATION
# ==========================================

async def main():

    print("\nConnecting to Trello MCP Server...")

    # Trello OAuth login.
    # FastMCP handles the browser-based OAuth flow.
    trello_client = Client(
        TRELLO_MCP_URL,
        auth="oauth"
    )

    async with MCPAdapter(trello_client) as adapter:

        # Discover Trello MCP tools
        trello_tools = await adapter.list_tools()

        print("\nAvailable Trello MCP Tools:")

        for t in trello_tools:
            print(f"- {t.name}")

        # Combine Trello MCP tools and Google Tasks tool
        all_tools = [
            *trello_tools,
            create_google_task
        ]

        # Create LangChain Agent
        model = ChatOpenAI(
            model="gpt-4.1-mini",
            temperature=0
        )

        agent = create_agent(
            model=model,
            tools=all_tools,
            system_prompt=SYSTEM_PROMPT
        )

        # User request
        user_request = """
        Retrieve my five most important active tasks from Trello.
        Schedule these tasks across the next five working days, assigning one task per day to a proposed time slot between 9:00 AM and 10:00 AM.
        Create these tasks in Google Tasks.
        Finally, provide me with a scheduling report.
       """
        #user_request = input("\nEnter your task planning request:\n\n")
        print("\nRunning Task Planning Agent...\n")

        result = await agent.ainvoke({
            "messages": [
                {
                    "role": "user",
                    "content": user_request
                }
            ]
        })

        print("\n========== FINAL REPORT ==========\n")

        print(result["messages"][-1].content)

        print("\n========== COMPLETED ==========\n")


# ==========================================
# 7. RUN APPLICATION
# ==========================================

if __name__ == "__main__":

    if not os.getenv("OPENAI_API_KEY"):
        raise EnvironmentError(
            "Please set OPENAI_API_KEY first."
        )

    asyncio.run(main())