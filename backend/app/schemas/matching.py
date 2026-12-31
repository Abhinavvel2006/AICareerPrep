from pydantic import BaseModel, Field
from typing import Any

class SkillMatch(BaseModel):
    matched: list[str] = Field(default_factory=list)
    missing: list[str] = Field(default_factory=list)

class MatchingBreakdown(BaseModel):
    required_skills: float = 0
    preferred_skills: float = 0
    tools_and_technologies: float = 0
    experience_and_qualifications: float = 0
    projects_and_responsibilities: float = 0
    experience_and_qualifications_applicable: bool = True

class ResumeJobMatch(BaseModel):
    ats_score: float = Field(ge=0, le=100)
    matching_breakdown: MatchingBreakdown

    required_skills: SkillMatch
    preferred_skills: SkillMatch
    tools_and_technologies: SkillMatch

    strengths: list[str] = Field(default_factory=list)
    weaknesses: list[str] = Field(default_factory=list)
    recommendations: list[str] = Field(default_factory=list)

    eligibility: str


class MatchingRequest(BaseModel):
    resume_id: int = Field(gt=0)
    job_requirement_id: int = Field(gt=0)

    resume_analysis: dict[str, Any]
    job_analysis: dict[str, Any]
