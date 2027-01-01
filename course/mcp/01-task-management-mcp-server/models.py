
from pydantic import BaseModel, Field
from typing import Literal

class TaskInput(BaseModel):

    title: str = Field(
        min_length=3,
        max_length=200
    )

    description: str = ""
    assigned_to: str = ""
    priority: Literal[
        "low",
        "medium",
        "high"
    ] = "medium"


class TaskStatusUpdate(BaseModel):

    status: Literal[
        "pending",
        "in_progress",
        "completed"
    ]
