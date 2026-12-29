import re

from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

class SemanticService:

    def __init__(self):
        self.model = SentenceTransformer(
            "BAAI/bge-small-en-v1.5"
        )

    def calculate_similarity(
        self,
        resume_text: str,
        job_text: str
    ) -> float:

        if not resume_text.strip() or not job_text.strip():
            return 0.0

        embeddings = self.model.encode(
            [resume_text, job_text],
            normalize_embeddings=True
        )

        similarity = cosine_similarity(
            [embeddings[0]],
            [embeddings[1]]
        )[0][0]

        return round(float(similarity), 4)


    def match_responsibilities(
        self,
        projects: list,
        responsibilities: list[str],
        threshold: float = 0.70
    ) -> list[dict]:

        results = []

        for responsibility in responsibilities:
            best_score = 0.0
            best_project = None

            for project in projects:
                project_text = self._extract_project_text(project)

                score = self.calculate_similarity(
                    project_text,
                    responsibility
                )

                if score > best_score:
                    best_score = score
                    best_project = project_text

            results.append({
                "responsibility": responsibility,
                "similarity": best_score,
                "matched": best_score >= threshold,
                "evidence": best_project
            })

        return results

    @staticmethod
    def _contains_keyword(text: str, keyword: str) -> bool:
        pattern = (
            r"(?<![a-z0-9])"
            + re.escape(keyword.lower())
            + r"(?![a-z0-9])"
        )
        return re.search(pattern, text.lower()) is not None

    def hybrid_match_responsibilities(
        self,
        projects: list,
        responsibilities: list[str],
        threshold: float = 0.70
    ) -> list[dict]:

        concept_groups = {
            "responsive_design": [
                "responsive",
                "mobile friendly",
                "media queries"
            ],
            "frontend": [
                "frontend",
                "front end",
                "react",
                "user interface",
                "ui components"
            ],
            "web_development": [
                "web application",
                "web applications",
                "web pages",
                "websites",
                "website",
                "html",
                "css"
            ],
            "rest_api": [
                "rest api",
                "rest apis",
                "restful api",
                "restful apis"
            ],
            "flask": ["flask"],
            "django": ["django"],
            "database": [
                "database",
                "mysql",
                "mongodb",
                "sqlite"
            ],
            "accounting": [
                "accounting",
                "financial management",
                "financial reporting"
            ]
        }

        results = []

        for responsibility in responsibilities:

            best_score = 0.0
            best_project = None
            best_evidence = []
            best_coverage = 0.0
            best_combined_score = 0.0

            responsibility_lower = responsibility.lower()

            required_concepts = []

            # Identify concepts explicitly mentioned in the responsibility.
            for concept, terms in concept_groups.items():
                if any(
                    self._contains_keyword(responsibility_lower, term)
                    for term in terms
                ):
                    required_concepts.append(concept)

            for project in projects:

                project_text = self._extract_project_text(project)
                project_lower = project_text.lower()

                score = self.calculate_similarity(
                    project_text,
                    responsibility
                )

                evidence = []

                for concept in required_concepts:
                    matched_terms = [
                        term for term in concept_groups[concept]
                        if self._contains_keyword(project_lower, term)
                    ]

                    if matched_terms:
                        evidence.extend(matched_terms)

                coverage = (
                    len(set(
                        concept for concept in required_concepts
                        if any(
                            self._contains_keyword(project_lower, term)
                            for term in concept_groups[concept]
                        )
                    )) / len(required_concepts)
                    if required_concepts else 0.0
                )

                # Prefer projects with stronger combined evidence.
                combined_score = (
                    score * 0.60 + coverage * 0.40
                    if required_concepts else score
                )

                if combined_score > best_combined_score:
                    best_combined_score = combined_score
                    best_score = score
                    best_project = project_text
                    best_evidence = list(set(evidence))
                    best_coverage = coverage

            # Require both semantic relevance and explicit evidence.
            matched = (
                best_score >= threshold
                and (
                    best_coverage >= 0.70
                    if required_concepts
                    else False
                )
            )

            results.append({
                "responsibility": responsibility,
                "similarity": best_score,
                "keyword_coverage": round(best_coverage, 4),
                "matched": matched,
                "evidence_keywords": best_evidence,
                "evidence": best_project
            })

        return results

    @staticmethod
    def _extract_project_text(project) -> str:
        """Extract meaningful project details from dictionaries or strings."""

        if isinstance(project, dict):
            return " ".join(
                str(value)
                for key, value in project.items()
                if key.lower() not in {"id", "url", "image"}
                and value is not None
            )

        return str(project)

semantic_service = SemanticService()
