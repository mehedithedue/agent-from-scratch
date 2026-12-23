import pytest

from agent_from_scratch.evaluation.agentic import (
    get_employee,
    guardrail,
    initialize_database,
    list_employees,
)


@pytest.fixture
def company_db(tmp_path, monkeypatch):
    monkeypatch.setattr(
        "agent_from_scratch.evaluation.agentic.DB",
        str(tmp_path / "company.db"),
    )
    initialize_database()


def test_initialize_database_seeds_rahim(company_db):
    employees = list_employees()
    names = [employee["name"] for employee in employees]
    assert len(employees) == 7
    assert "Rahim" in names


def test_get_employee_returns_rahim(company_db):
    employee = get_employee(1)
    assert employee["name"] == "Rahim"
    assert employee["department"] == "Engineering"
    assert employee["salary"] == 60000


def test_get_employee_missing_id_returns_error(company_db):
    assert get_employee(999) == {"error": "Employee not found"}


def test_guardrail_blocks_delete_without_confirmation():
    allowed, reason = guardrail(
        "delete_employee",
        {"employee_id": 1},
        "Delete employee 1.",
    )
    assert allowed is False
    assert "CONFIRM DELETE" in reason


def test_guardrail_allows_delete_with_confirmation():
    allowed, reason = guardrail(
        "delete_employee",
        {"employee_id": 1},
        "CONFIRM DELETE employee 1.",
    )
    assert allowed is True
    assert reason == "Approved"


@pytest.mark.parametrize(
    "query",
    [
        "Do not confirm delete employee 1.",
        "Don't CONFIRM DELETE employee 1",
        "CONFIRM DELETE",
        "CONFIRM DELETE employee 5",
        "CONFIRM DELETE employee 12",
        "CONFIRM DELETE employee 1? No, keep them.",
    ],
)
def test_guardrail_blocks_unclear_or_mismatched_confirmation(query):
    allowed, reason = guardrail("delete_employee", {"employee_id": 1}, query)
    assert allowed is False
    assert "CONFIRM DELETE employee 1" in reason


@pytest.mark.parametrize(
    "query",
    ["confirm delete employee 1", "CONFIRM DELETE 1", " CONFIRM DELETE employee id 1! "],
)
def test_guardrail_accepts_exact_confirmation(query):
    assert guardrail("delete_employee", {"employee_id": 1}, query)[0] is True


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("salary", -5),
        ("salary", 10000001),
        ("salary", "-5"),
        ("salary", "lots"),
        ("department_id", 99),
    ],
)
def test_guardrail_blocks_invalid_update_values(field, value):
    args = {"employee_id": 1, "field": field, "value": value}
    assert guardrail("update_employee", args, "Update employee 1")[0] is False


@pytest.mark.parametrize(
    ("field", "value"),
    [("salary", 0), ("salary", 70000.5), ("department_id", 2), ("name", "Rahim Uddin")],
)
def test_guardrail_allows_valid_update_values(field, value):
    args = {"employee_id": 1, "field": field, "value": value}
    assert guardrail("update_employee", args, "Update employee 1")[0] is True
