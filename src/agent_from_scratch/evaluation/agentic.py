
import os
import re
import json
import sqlite3
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

MODEL = os.getenv("OPENAI_MODEL", "gpt-4.1-mini")
DB = "company.db"
_client = None


def get_client():
    """Create the OpenAI client on first model call, not at import."""
    global _client
    if _client is None:
        _client = OpenAI(
            api_key=os.getenv("OPENAI_API_KEY")
        )
    return _client

# =====================================================
# 1. DATABASE INITIALIZATION
# =====================================================
def get_connection():
    conn = sqlite3.connect(DB)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn

def initialize_database():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS departments (
                id INTEGER PRIMARY KEY,
                name TEXT UNIQUE NOT NULL
            )
        """)

        conn.execute("""
            CREATE TABLE IF NOT EXISTS employees (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL,
                salary REAL NOT NULL,
                department_id INTEGER,
                FOREIGN KEY(department_id)
                    REFERENCES departments(id)
            )
        """)

        # Seed data
        conn.executemany("""
            INSERT OR IGNORE INTO departments(id, name)
            VALUES (?, ?)
        """, [
            (1, "Engineering"),
            (2, "HR"),
            (3, "Marketing"),
            (4, "Finance")
        ])

        count = conn.execute(
            "SELECT COUNT(*) FROM employees"
        ).fetchone()[0]

        if count == 0:
            conn.executemany("""
                INSERT INTO employees
                (name, email, salary, department_id)
                VALUES (?, ?, ?, ?)
            """, [
                ("Rahim", "rahim@company.com", 60000, 1),
                ("Karim", "karim@company.com", 75000, 1),
                ("Sumaiya", "sumaiya@company.com", 55000, 2),
                ("Nadia", "nadia@company.com", 85000, 3),
                ("Hasan", "hasan@company.com", 90000, 4),
                ("Fahim", "fahim@company.com", 45000, 1),
                ("Mitu", "mitu@company.com", 65000, 2)
            ])

# =====================================================
# 2. DATABASE TOOL FUNCTIONS (12 TOOLS)
# =====================================================
def list_employees():
    """Return all employees."""
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT e.id, e.name, e.email, e.salary,
                   d.name AS department
            FROM employees e
            LEFT JOIN departments d
                ON e.department_id = d.id
        """).fetchall()
    return [dict(row) for row in rows]


def get_employee(employee_id):
    """Get employee by ID."""
    with get_connection() as conn:
        row = conn.execute("""
            SELECT e.*, d.name AS department
            FROM employees e
            LEFT JOIN departments d
                ON e.department_id = d.id
            WHERE e.id = ?
        """, (employee_id,)).fetchone()
    return dict(row) if row else {"error": "Employee not found"}

def search_employees(keyword):
    """Search employees by name or email."""
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT * FROM employees
            WHERE name LIKE ? OR email LIKE ?
        """, (f"%{keyword}%", f"%{keyword}%")).fetchall()
    return [dict(row) for row in rows]

def add_employee(name, email, salary, department_id):
    """Insert a new employee."""
    with get_connection() as conn:
        cursor = conn.execute("""
            INSERT INTO employees
            (name, email, salary, department_id)
            VALUES (?, ?, ?, ?)
        """, (name, email, salary, department_id))
    return {"success": True, "employee_id": cursor.lastrowid}

def update_employee(employee_id, field, value):
    """Update an employee field."""
    allowed_fields = {
        "name", "email", "salary", "department_id"
    }
    if field not in allowed_fields:
        return {"error": "Invalid field"}
    with get_connection() as conn:
        cursor = conn.execute(
            f"UPDATE employees SET {field} = ? WHERE id = ?",
            (value, employee_id)
        )
    return {
        "success": cursor.rowcount > 0,
        "message": "Updated" if cursor.rowcount else "Employee not found"
    }


def delete_employee(employee_id):
    """Delete employee by ID."""
    with get_connection() as conn:
        cursor = conn.execute(
            "DELETE FROM employees WHERE id = ?",
            (employee_id,)
        )
    return {"success": cursor.rowcount > 0}

def get_department_employees(department_name):
    """Get all employees in a department."""
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT e.id, e.name, e.salary, d.name AS department
            FROM employees e
            JOIN departments d
                ON e.department_id = d.id
            WHERE d.name LIKE ?
        """, (department_name,)).fetchall()
    return [dict(row) for row in rows]

def get_average_salary():
    """Calculate average salary."""
    with get_connection() as conn:
        result = conn.execute(
            "SELECT AVG(salary) FROM employees"
        ).fetchone()[0]
    return {"average_salary": result}

def get_top_paid_employees(limit):
    """Get highest-paid employees."""
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT name, salary
            FROM employees
            ORDER BY salary DESC
            LIMIT ?
        """, (limit,)).fetchall()
    return [dict(row) for row in rows]

def get_department_summary():
    """Get employee count by department."""
    with get_connection() as conn:
        rows = conn.execute("""
            SELECT d.name AS department,
                   COUNT(e.id) AS employee_count
            FROM departments d
            LEFT JOIN employees e
                ON d.id = e.department_id
            GROUP BY d.id, d.name
        """).fetchall()
    return [dict(row) for row in rows]

def transfer_employee(employee_id, department_id):
    """Transfer employee to another department."""
    return update_employee(
        employee_id,
        "department_id",
        department_id
    )

def get_salary_statistics():
    """Get minimum, maximum and average salary."""
    with get_connection() as conn:
        row = conn.execute("""
            SELECT MIN(salary) AS minimum,
                   MAX(salary) AS maximum,
                   AVG(salary) AS average
            FROM employees
        """).fetchone()
    return dict(row)


# =====================================================
# 3. TOOL REGISTRY
# =====================================================
TOOL_FUNCTIONS = {
    "list_employees": list_employees,
    "get_employee": get_employee,
    "search_employees": search_employees,
    "add_employee": add_employee,
    "update_employee": update_employee,
    "delete_employee": delete_employee,
    "get_department_employees": get_department_employees,
    "get_average_salary": get_average_salary,
    "get_top_paid_employees": get_top_paid_employees,
    "get_department_summary": get_department_summary,
    "transfer_employee": transfer_employee,
    "get_salary_statistics": get_salary_statistics
}

# =====================================================
# 4. FUNCTION TOOL DEFINITIONS
# =====================================================
def tool(name, description, properties=None, required=None):
    return {
        "type": "function",
        "name": name,
        "description": description,
        "parameters": {
            "type": "object",
            "properties": properties or {},
            "required": required or [],
            "additionalProperties": False
        },
        "strict": True
    }

tools = [
    tool("list_employees", "List all employees."),
    tool("get_employee", "Get employee by ID.", {
        "employee_id": {"type": "integer"}
    }, ["employee_id"]),

    tool("search_employees", "Search by name or email.", {
        "keyword": {"type": "string"}
    }, ["keyword"]),

    tool("add_employee", "Add a new employee.", {
        "name": {"type": "string"},
        "email": {"type": "string"},
        "salary": {"type": "number"},
        "department_id": {"type": "integer"}
    }, ["name", "email", "salary", "department_id"]),

    tool("update_employee", "Update an employee field.", {
        "employee_id": {"type": "integer"},
        "field": {"type": "string"},
        "value": {
            "type": ["string", "number", "integer"]
        }
    }, ["employee_id", "field", "value"]),

    tool("delete_employee", "Delete employee by ID.", {
        "employee_id": {"type": "integer"}
    }, ["employee_id"]),

    tool("get_department_employees", "Get department employees.", {
        "department_name": {"type": "string"}
    }, ["department_name"]),

    tool("get_average_salary", "Calculate average salary."),

    tool("get_top_paid_employees", "Get highest paid employees.", {
        "limit": {"type": "integer"}
    }, ["limit"]),

    tool("get_department_summary", "Get department-wise employee count."),
    tool("transfer_employee", "Transfer employee to another department.", {
        "employee_id": {"type": "integer"},
        "department_id": {"type": "integer"}
    }, ["employee_id", "department_id"]),
    tool("get_salary_statistics", "Get minimum, maximum and average salary.")
]

# =====================================================
# 5. GUARDRAIL
# =====================================================
def guardrail(tool_name, args, original_query):
    # Only registered tools can execute
    if tool_name not in TOOL_FUNCTIONS:
        return False, "Unauthorized tool"

    # Protect destructive operation
    if tool_name == "delete_employee":
        employee_id = args["employee_id"]
        # The whole message must be the confirmation, so "do not confirm
        # delete" or a confirmation for another employee never counts.
        confirmation = rf"confirm delete (employee )?(id )?{employee_id}[.!]?"
        if not re.fullmatch(confirmation, original_query.strip(), re.IGNORECASE):
            return False, (
                "Deletion blocked. To confirm, the user must send exactly: "
                f"CONFIRM DELETE employee {employee_id}"
            )

    # update_employee names its column in "field", so check it like a direct argument
    if tool_name == "update_employee" and args["field"] in ("salary", "department_id"):
        args = {**args, args["field"]: args["value"]}

    # Validate salary
    if "salary" in args:
        salary = args["salary"]
        if not isinstance(salary, (int, float)) or not 0 <= salary <= 10000000:
            return False, "Salary must be a number from 0 to 10000000"

    # Validate employee ID
    if "employee_id" in args and args["employee_id"] <= 0:
        return False, "Invalid employee ID"

    # Validate department ID
    if "department_id" in args:
        if args["department_id"] not in [1, 2, 3, 4]:
            return False, "Invalid department ID"

    # Validate top employee limit
    if tool_name == "get_top_paid_employees":
        if not 1 <= args["limit"] <= 50:
            return False, "Limit must be between 1 and 50"
    return True, "Approved"

# =====================================================
# 6. AGENTIC LOOP
# =====================================================
def run_agent(user_query):
    instructions = """
    You are an Employee Management AI Agent.
    You have access to 12 database tools.
    Rules:
    1. Understand the user's intent.
    2. Select the appropriate tool.
    3. You may call multiple tools when necessary.
    4. Analyze tool results before deciding the next step.
    5. Never invent database information.
    6. Never generate SQL yourself.
    7. Explain the final result clearly.
    8. Do not perform operations outside your tools.
    """
    conversation = [
        {"role": "user", "content": user_query}
    ]

    MAX_ITERATIONS = 10
    for iteration in range(MAX_ITERATIONS):
        print(f"\n[AGENT LOOP: {iteration + 1}]")
        response = get_client().responses.create(
            model=MODEL,
            instructions=instructions,
            input=conversation,  # pyright: ignore[reportArgumentType]
            tools=tools  # pyright: ignore[reportArgumentType]
        )

        # Preserve model output and tool calls
        conversation.extend(response.output)
        function_calls = [
            item for item in response.output
            if item.type == "function_call"
        ]
        # No more tools: agent has finished
        if not function_calls:
            print("\n[AGENT FINISHED]")
            return response.output_text

        # Execute requested tools
        for call in function_calls:
            tool_name = call.name
            args = json.loads(call.arguments)
            print(f"\n[TOOL REQUEST] {tool_name}")
            print("[ARGUMENTS]", args)

            # Guardrail validation
            approved, reason = guardrail(
                tool_name,
                args,
                user_query
            )
            if approved:
                try:
                    result = TOOL_FUNCTIONS[tool_name](**args)
                except Exception as error:
                    result = {
                        "error": str(error)
                    }
            else:
                result = {
                    "blocked_by_guardrail": True,
                    "reason": reason
                }

            print("[TOOL RESULT]", result)
            # Return tool output to LLM
            conversation.append({
                "type": "function_call_output",
                "call_id": call.call_id,
                "output": json.dumps(
                    result,
                    default=str
                )
            })

    return "Maximum agent iterations reached."

# =====================================================
# 7. APPLICATION ENTRY POINT
# =====================================================
if __name__ == "__main__":
    initialize_database()
    print("=" * 50)
    print("EMPLOYEE MANAGEMENT AGENT")
    print("=" * 50)
    while True:
        query = input("\nYou: ").strip()
        if query.lower() in ["exit", "quit"]:
            break
        if not query:
            continue
        answer = run_agent(query)
        print("\nAgent:", answer)
