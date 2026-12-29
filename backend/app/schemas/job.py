from pydantic import BaseModel, Field
from typing import Optional


class JobInfo(BaseModel):
    job_title: Optional[str] = None
    company: Optional[str] = None
    location: Optional[str] = None
    employment_type: Optional[str] = None
    experience_required: Optional[str] = None
    salary_range: Optional[str] = None


class JobSkills(BaseModel):
    required: list[str] = Field(default_factory=list)
    preferred: list[str] = Field(default_factory=list)
    tools_and_technologies: list[str] = Field(default_factory=list)
    soft_skills: list[str] = Field(default_factory=list)


class JobDescription(BaseModel):
    job_info: JobInfo = Field(default_factory=JobInfo)
    summary: Optional[str] = None
    responsibilities: list[str] = Field(default_factory=list)
    qualifications: list[str] = Field(default_factory=list)
    skills: JobSkills = Field(default_factory=JobSkills)
    benefits: list[str] = Field(default_factory=list)
