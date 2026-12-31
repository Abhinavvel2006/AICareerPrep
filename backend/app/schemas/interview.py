from typing import Any

from pydantic import BaseModel, Field


class InterviewStartRequest(BaseModel):
    ats_result_id: int = Field(gt=0)
    resume_analysis: dict[str, Any] | None = None
    job_analysis: dict[str, Any] | None = None
    matching: dict[str, Any] | None = None


class InterviewAnswerRequest(BaseModel):
    session_id: int = Field(gt=0)
    question_id: int | None = Field(default=None, gt=0)
    question_number: int | None = Field(default=None, ge=1, le=15)
    answer_text: str = Field(min_length=1)


class InterviewCompleteRequest(BaseModel):
    session_id: int = Field(gt=0)
