import re
from typing import Any

from ..schemas.matching import (
    ResumeJobMatch,
    SkillMatch,
    MatchingBreakdown,
)
from .semantic_service import semantic_service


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
    def _extract_analysis(data: Any) -> dict:

        data = MatchingService._to_dict(data)

        # Handle Swagger wrapper
        if "additionalProp1" in data:
            return MatchingService._extract_analysis(
                data["additionalProp1"]
            )

        # Handle API response wrapper
        if isinstance(data.get("analysis"), dict):
            return MatchingService._extract_analysis(
                data["analysis"]
            )

        # Validate extracted analysis
        if not any(
            key in data
            for key in ("skills", "job_info", "personal_info", "projects")
        ):
            raise ValueError(
                "Invalid resume or job analysis structure."
            )

        return data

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
    def _canonicalize_text(text: str) -> str:

        aliases = {
            "html5": "html",
            "css3": "css",
            "reactjs": "react.js",
            "nodejs": "node.js",
            "expressjs": "express.js",

            # Responsive web design terminology
            "responsive web design": "responsive design",
            "responsive website": "responsive design",
            "responsive websites": "responsive design",
            "mobile friendly": "responsive design",
            "mobile-friendly": "responsive design",
            "mobile responsive": "responsive design",
            "mobile responsiveness": "responsive design",

            "git and github": "version control",
            "git": "version control",
            "github": "version control",
        }

        normalized = MatchingService._normalize(text)

        for alias, canonical in aliases.items():
            pattern = (
                r"(?<![a-z0-9])"
                + re.escape(MatchingService._normalize(alias))
                + r"(?![a-z0-9])"
            )

            normalized = re.sub(pattern, canonical, normalized)

        return normalized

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

        normalized_resume = MatchingService._canonicalize_text(
            resume_text
        )

        # Normalize and remove duplicate job skills.
        unique_skills = []
        seen = set()

        for skill in job_skills:
            canonical_skill = MatchingService._canonicalize_text(skill)

            if canonical_skill not in seen:
                seen.add(canonical_skill)
                unique_skills.append((skill, canonical_skill))

        for skill, normalized_skill in unique_skills:

            equivalent_terms = {
                "version control": ["git", "github", "git version control"],
                "frontend development": [
                    "frontend",
                    "front-end development",
                    "front end development",
                    "front-end",
                    "front end",
                ],
            }

            alternatives = equivalent_terms.get(normalized_skill, [])

            is_matched = (
                MatchingService._contains_term(
                    normalized_resume,
                    normalized_skill
                )
                or any(
                    MatchingService._contains_term(normalized_resume, term)
                    for term in alternatives
                )
            )

            if is_matched:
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
            return 0.0

        return round(
            len(match.matched) / total * 100,
            2
        )

    
    @staticmethod
    def _evaluate_education(resume: dict, qualifications: list[str]) -> SkillMatch:
        """Evaluate education requirements against resume education details."""

        education = resume.get("education", [])
        education_text = MatchingService._canonicalize_text(
            MatchingService._collect_text(education)
        )

        matched = []
        missing = []

        education_keywords = [
            "computer science",
            "information technology",
            "information technology or computer science",
            "bachelor",
            "degree",
            "currently pursuing",
        ]

        for qualification in qualifications:
            normalized = MatchingService._canonicalize_text(qualification)

            # Only evaluate qualifications that explicitly concern education.
            if not any(
                MatchingService._contains_term(normalized, keyword)
                for keyword in education_keywords
            ):
                continue

            # Avoid treating generic words like "degree" as sufficient evidence.
            specific_terms = [
                term for term in [
                    "computer science",
                    "information technology",
                    "bachelor",
                ]
                if MatchingService._contains_term(normalized, term)
            ]

            if specific_terms and any(
                MatchingService._contains_term(education_text, term)
                for term in specific_terms
            ):
                matched.append(qualification)
            else:
                missing.append(qualification)

        return SkillMatch(matched=matched, missing=missing)


    @staticmethod
    def _evaluate_experience(resume: dict, experience_required: str | None) -> SkillMatch:
        """Evaluate experience requirements without treating generic eligibility text as a skill."""

        if not experience_required:
            return SkillMatch()

        normalized_requirement = MatchingService._normalize(
            experience_required
        )

        # Freshers are explicitly allowed; no minimum experience is required.
        if "fresher" in normalized_requirement:
            return SkillMatch(
                matched=[experience_required],
                missing=[]
            )

        experience_text = MatchingService._canonicalize_text(
            MatchingService._collect_text(
                resume.get("experience", [])
            )
        )

        if MatchingService._contains_term(
            experience_text,
            experience_required
        ):
            return SkillMatch(
                matched=[experience_required],
                missing=[]
            )

        return SkillMatch(
            matched=[],
            missing=[experience_required]
        )

    @staticmethod
    def _match_project_responsibilities(
        projects: list,
        responsibilities: list[str]
    ) -> SkillMatch:
        """Match job responsibilities against project descriptions."""

        project_text = MatchingService._canonicalize_text(
            MatchingService._collect_text(projects)
        )

        concept_groups = {
            "responsive design": [
                "responsive", "mobile friendly", "media queries", "bootstrap"
            ],
            "web development": [
                "html", "css", "javascript", "web application", "web development"
            ],
            "frontend development": [
                "react", "frontend", "user interface", "ui components"
            ],
            "backend development": [
                "django", "flask", "node.js", "express.js", "backend", "api"
            ],
            "database management": [
                "mysql", "mongodb", "sqlite", "database"
            ],
            "bug fixing": [
                "debugging", "bug fixing", "troubleshooting", "error handling"
            ],
            "version control": [
                "git", "github", "version control"
            ]
        }

        matched = []
        missing = []

        for responsibility in responsibilities:
            normalized_responsibility = (
                MatchingService._canonicalize_text(responsibility)
            )

            relevant_concepts = []

            for concept, terms in concept_groups.items():
                if any(
                    MatchingService._contains_term(
                        normalized_responsibility,
                        term
                    )
                    for term in terms
                ):
                    relevant_concepts.append(concept)

            if not relevant_concepts:
                missing.append(responsibility)
                continue

            concept_matches = any(
                any(
                    MatchingService._contains_term(project_text, term)
                    for term in concept_groups[concept]
                )
                for concept in relevant_concepts
            )

            if concept_matches:
                matched.append(responsibility)
            else:
                missing.append(responsibility)

        return SkillMatch(
            matched=matched,
            missing=missing
        )

    def analyze(
        self,
        resume_analysis: Any,
        job_analysis: Any
    ) -> ResumeJobMatch:

        resume = self._extract_analysis(resume_analysis)
        job = self._extract_analysis(job_analysis)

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

        education_match = self._evaluate_education(
            resume,
            qualifications
        )

        experience_match = self._evaluate_experience(
            resume,
            experience_required
        )

        experience_match = SkillMatch(
            matched=education_match.matched + experience_match.matched,
            missing=education_match.missing + experience_match.missing
        )

        print("\n--- EXPERIENCE & EDUCATION DEBUG ---")

        print("Resume Education:")
        print(resume.get("education", []))

        print("Resume Experience:")
        print(resume.get("experience", []))

        print("Job Qualifications:")
        print(qualifications)

        print("Experience Required:")
        print(experience_required)

        print("Education Matched:", education_match.matched)
        print("Education Missing:", education_match.missing)

        print("Experience Matched:", experience_match.matched)
        print("Experience Missing:", experience_match.missing)

        print("------------------------------------\n")

        # Project and responsibility matching
        responsibilities = job.get("responsibilities", [])

        # Combine project and internship experience evidence.
        projects = resume.get("projects", [])
        experiences = resume.get("experience", [])

        combined_evidence = []

        # Add project evidence.
        for project in projects:
            project_data = (
                project.model_dump()
                if hasattr(project, "model_dump")
                else project
            )

            if not isinstance(project_data, dict):
                continue

            combined_evidence.append({
                **project_data,
                "evidence_source": "Project"
            })

        # Add internship and work experience evidence.
        for experience in experiences:
            experience_data = (
                experience.model_dump()
                if hasattr(experience, "model_dump")
                else experience
            )

            if not isinstance(experience_data, dict):
                continue

            role = experience_data.get("role") or "Internship"
            company = experience_data.get("company") or ""

            combined_evidence.append({
                "name": f"Experience: {role} at {company}",
                "technologies": [],
                "description": experience_data.get("description", []),
                "evidence_source": "Experience"
            })

        # Hybrid semantic + keyword matching.
        project_evidence = semantic_service.hybrid_match_responsibilities(
            projects=combined_evidence,
            responsibilities=responsibilities,
            threshold=0.70
        )

        # Convert hybrid results into the existing SkillMatch schema
        project_match = SkillMatch(
            matched=[
                item["responsibility"]
                for item in project_evidence
                if item["matched"]
            ],
            missing=[
                item["responsibility"]
                for item in project_evidence
                if not item["matched"]
            ]
        )

        experience_qualification_applicable = bool(
            experience_match.matched or experience_match.missing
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
            experience_and_qualifications_applicable=(
                experience_qualification_applicable
            ),
        )

        # Weighted overall score
        category_matches = {
            "required_skills": required,
            "preferred_skills": preferred,
            "tools_and_technologies": technologies,
            "experience_and_qualifications": experience_match,
            "projects_and_responsibilities": project_match,
        }

        weighted_score = 0
        active_weight = 0

        for category, weight in WEIGHTS.items():
            match = category_matches[category]

            total = len(match.matched) + len(match.missing)

            # Skip categories without requirements
            if total == 0:
                continue

            category_score = self._percentage(match)

            weighted_score += category_score * weight
            active_weight += weight

        score = (
            round(weighted_score / active_weight, 2)
            if active_weight > 0
            else 0.0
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
            weaknesses.append(
            f"Missing {len(preferred.missing)} preferred skills."
            )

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
            "Your projects and experience do not directly demonstrate "
            "all identified job responsibilities."
        )

            recommendations.append(
            "Add specific, truthful project or internship examples "
            "demonstrating: "
            + ", ".join(project_match.missing)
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
