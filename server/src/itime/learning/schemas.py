from typing import Literal
from uuid import UUID

from pydantic import Field, field_validator

from itime.schemas import Input


class CourseInput(Input):
    operation_id: UUID
    title: str = Field(min_length=1, max_length=120)
    subject: str = Field(min_length=1, max_length=80)
    goal: str = Field(min_length=1, max_length=1500)
    description: str = Field(default="", max_length=1500)

    @field_validator("title", "subject", "goal")
    @classmethod
    def nonempty(cls, value: str) -> str:
        if not value.strip():
            raise ValueError("不能为空")
        return value.strip()


class UpdateCourse(CourseInput):
    expected_version: int = Field(ge=1)


class GenerateInput(Input):
    operation_id: UUID
    expected_version: int = Field(ge=1)
    minutes: int = Field(default=25, ge=5, le=180)
    attention: Literal["low", "normal", "high"] = "normal"
    question: str = Field(default="", max_length=1000)


class FeedbackInput(Input):
    progress: str = Field(default="", max_length=1500)
    next_step: str = Field(default="", max_length=1500)
    operation_id: UUID
    outcome: Literal["completed", "partial", "blocked"]
    reflection: str = Field(default="", max_length=1500)


class StartInput(Input):
    operation_id: UUID
