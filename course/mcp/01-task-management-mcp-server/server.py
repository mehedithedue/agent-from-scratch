from mcp.server import MCPServer
import database
from models import TaskInput

mcp = MCPServer(
    "Task Management MCP Server",
    instructions=(
        "Provides task management operations "
        "for enterprise applications."
    )
)

database.initialize_database()

@mcp.tool()
def create_task(
    title: str,
    description: str = "",
    assigned_to: str = "",
    priority: str = "medium"
) -> dict:
    """
    Create a new task.

    Priority must be low, medium or high.
    """

    task = TaskInput(
        title=title,
        description=description,
        assigned_to=assigned_to,
        priority=priority
    )

    task_id = database.create_task(
        task.title,
        task.description,
        task.assigned_to,
        task.priority
    )

    return {
        "success": True,
        "task_id": task_id,
        "message": "Task created successfully"
    }

@mcp.tool()
def get_task(task_id: int) -> dict:
    """
    Retrieve a task using its ID.
    """

    task = database.get_task(task_id)

    if not task:
        return {
            "success": False,
            "message": "Task not found"
        }

    return task

@mcp.tool()
def list_tasks(
    status: str = ""
) -> list:
    """
    Retrieve all tasks or filter by status.
    """

    if status and status not in [
        "pending",
        "in_progress",
        "completed"
    ]:
        raise ValueError("Invalid task status")

    return database.list_tasks(
        status if status else None
    )

@mcp.tool()
def update_task_status(
    task_id: int,
    status: str
) -> dict:
    """
    Update the status of an existing task.
    """

    allowed_statuses = [
        "pending",
        "in_progress",
        "completed"
    ]

    if status not in allowed_statuses:
        raise ValueError("Invalid status")

    updated = database.update_task_status(
        task_id,
        status
    )

    return {
        "success": updated,
        "message": (
            "Task updated"
            if updated
            else "Task not found"
        )
    }

@mcp.resource("task://all")
def all_tasks() -> str:
    """
    Provides all available tasks.
    """

    import json

    tasks = database.list_tasks()

    return json.dumps(
        tasks,
        default=str,
        indent=2
    )

@mcp.resource("task://{task_id}")
def task_details(task_id: int) -> str:
    """
    Provides details of a specific task.
    """

    import json

    task = database.get_task(task_id)

    if not task:
        return "Task not found"

    return json.dumps(
        task,
        default=str,
        indent=2
    )

@mcp.prompt()
def task_summary(
    department: str,
    period: str = "this month"
) -> str:
    """
    Generate a task summary instruction.
    """

    return f"""
    Analyze the tasks for the
    {department} department.

    Reporting period: {period}

    Provide:

    1. Total tasks
    2. Completed tasks
    3. Pending tasks
    4. Delayed tasks
    5. Key observations
    6. Recommendations
    """

if __name__ == "__main__":
    mcp.run()