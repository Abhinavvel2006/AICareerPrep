import re
from typing import Any

from ..schemas.matching import (
    ResumeJobMatch,
    SkillMatch,
    MatchingBreakdown,
)


# Initial configurable scoring weights
WEIGHTS = {
    "required_skills": 40,
    "preferred_skills": 15,
    "tools_and_technologies": 20,
    "experience_and_qualifications": 15,
    "projects_and_responsibilities": 10,
}

# Initial eligibility threshold; configurable later
ELIGIBILITY_THRESHOLD = 65


class MatchingService:

    @staticmethod
    def _to_dict(data: Any) -> dict:
        if hasattr(data, "model_dump"):
            return data.model_dump()
        if isinstance(data, dict):
            return data
        raise TypeError("Expected a Pydantic model or dictionary")

    @staticmethod
    def _collect_text(data: Any) -> str:
        """Collect text values recursively from structured data."""
        values = []

        if isinstance(data, dict):
            for value in data.values():
                values.append(MatchingService._collect_text(value))

        elif isinstance(data, list):
            for value in data:
                values.append(MatchingService._collect_text(value))

        elif isinstance(data, str):
            values.append(data)

        elif isinstance(data, (int, float)):
            values.append(str(data))

        return " ".join(values)

    @staticmethod
    def _normalize(text: str) -> str:
        return re.sub(r"[^a-z0-9+#.]+", " ", text.lower()).strip()

    @staticmethod
    def _contains_term(text: str, term: str) -> bool:
        normalized_text = MatchingService._normalize(text)
        normalized_term = MatchingService._normalize(term)

        if not normalized_term:
            return False

        # Match complete phrases, not partial words.
        pattern = (
            r"(?<![a-z0-9])"
            + re.escape(normalized_term)
            + r"(?![a-z0-9])"
        )

        return re.search(pattern, normalized_text) is not None

    @staticmethod
    def _match_skills(
        resume_text: str,
        job_skills: list[str]
    ) -> SkillMatch:

        matched = []
        missing = []

        for skill in job_skills:
            if MatchingService._contains_term(resume_text, skill):
                matched.append(skill)
            else:
                missing.append(skill)

        return SkillMatch(
            matched=matched,
            missing=missing
        )

    @staticmethod
    def _percentage(match: SkillMatch) -> float:
        total = len(match.matched) + len(match.missing)

        if total == 0:
            return 100.0

        return round(len(match.matched) / total * 100, 2)

    def analyze(
        self,
        resume_analysis: Any,
        job_analysis: Any
    ) -> ResumeJobMatch:

        resume = self._to_dict(resume_analysis)
        job = self._to_dict(job_analysis)

        resume_text = self._normalize(
            self._collect_text(resume)
        )

        job_skills = job.get("skills", {})

        # Skill matching
        required = self._match_skills(
            resume_text,
            job_skills.get("required", [])
        )

        preferred = self._match_skills(
            resume_text,
            job_skills.get("preferred", [])
        )

        technologies = self._match_skills(
            resume_text,
            job_skills.get("tools_and_technologies", [])
        )

        # Experience and qualification matching
        qualifications = job.get("qualifications", [])
        experience_required = (
            job.get("job_info", {}).get("experience_required")
        )

        experience_terms = list(qualifications)

        if experience_required:
            experience_terms.append(experience_required)

        experience_match = self._match_skills(
            resume_text,
            experience_terms
        )

        # Project and responsibility matching
        responsibilities = job.get("responsibilities", [])

        project_text = self._normalize(
            self._collect_text(resume.get("projects", []))
        )

        project_match = self._match_skills(
            project_text,
            responsibilities
        )

        # Category scores
        breakdown = MatchingBreakdown(
            required_skills=self._percentage(required),
            preferred_skills=self._percentage(preferred),
            tools_and_technologies=self._percentage(technologies),
            experience_and_qualifications=self._percentage(
                experience_match
            ),
            projects_and_responsibilities=self._percentage(
                project_match
            ),
        )

        # Weighted overall score
        score = round(
            sum(
                getattr(breakdown, category) * weight
                for category, weight in WEIGHTS.items()
            ) / 100,
            2
        )

        strengths = []
        weaknesses = []
        recommendations = []

        if required.matched:
            strengths.append(
                f"Matched {len(required.matched)} required skills."
            )

        if required.missing:
            weaknesses.append(
                f"Missing {len(required.missing)} required skills."
            )
            recommendations.append(
                "Improve or demonstrate these required skills: "
                + ", ".join(required.missing)
            )

        if preferred.missing:
            recommendations.append(
                "Consider developing preferred skills: "
                + ", ".join(preferred.missing)
            )

        if project_match.matched:
            strengths.append(
                "Your projects demonstrate some job-related responsibilities."
            )

        if project_match.missing:
            weaknesses.append(
                "Your listed projects do not directly demonstrate "
                "all identified job responsibilities."
            )

        eligibility = (
            "Eligible"
            if score >= ELIGIBILITY_THRESHOLD
            else "Not Eligible"
        )

        return ResumeJobMatch(
            ats_score=score,
            matching_breakdown=breakdown,
            required_skills=required,
            preferred_skills=preferred,
            tools_and_technologies=technologies,
            strengths=strengths,
            weaknesses=weaknesses,
            recommendations=recommendations,
            eligibility=eligibility,
        )


matching_service = MatchingService()
