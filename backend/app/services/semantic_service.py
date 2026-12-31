import re

from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

class SemanticService:

    def __init__(self):
        self.model = None

    def _get_model(self):
        if self.model is None:
            self.model = SentenceTransformer(
                "BAAI/bge-small-en-v1.5"
            )
        return self.model

    def calculate_similarity(
        self,
        resume_text: str,
        job_text: str
    ) -> float:

        if not resume_text.strip() or not job_text.strip():
            return 0.0

        embeddings = self._get_model().encode(
            [resume_text, job_text],
            normalize_embeddings=True
        )

        similarity = cosine_similarity(
            [embeddings[0]],
            [embeddings[1]]
        )[0][0]

        return round(float(similarity), 4)

    @staticmethod
    def _normalize_text(text: str) -> str:
        """Normalize text for consistent keyword matching."""

        text = text.lower().replace("-", " ")
        text = re.sub(r"[^a-z0-9+#.]+", " ", text)

        return re.sub(r"\s+", " ", text).strip()

    @staticmethod
    def _contains_keyword(text: str, keyword: str) -> bool:
        normalized_text = SemanticService._normalize_text(text)
        normalized_keyword = SemanticService._normalize_text(keyword)

        if not normalized_keyword:
            return False

        pattern = (
            r"(?<![a-z0-9])"
            + re.escape(normalized_keyword)
            + r"(?![a-z0-9])"
        )

        return re.search(pattern, normalized_text) is not None

    @staticmethod
    def _is_technology_only_evidence(text: str) -> bool:
        """Prevent a technology name alone from proving implementation."""

        technology_terms = {
            "html", "html5", "css", "css3",
            "javascript", "js", "react", "react.js",
            "python", "java", "dart", "flutter",
            "django", "flask", "fastapi",
            "node.js", "express.js",
            "mysql", "mongodb", "sqlite", "sql",
            "firebase", "bootstrap"
        }

        normalized = SemanticService._normalize_text(text)
        return normalized in technology_terms

    @staticmethod
    def _requires_web_evidence(responsibility: str) -> bool:
        web_terms = [
            "website", "web page", "web pages",
            "web application", "web development",
            "frontend web", "frontend development",
            "frontend issues", "frontend applications",
            "web interface", "web interfaces",
            "website navigation", "website layout"
        ]

        return any(
            SemanticService._contains_keyword(responsibility, term)
            for term in web_terms
        )

    @staticmethod
    def _requires_explicit_testing_evidence(
        responsibility: str
    ) -> bool:
        terms = [
            "testing",
            "test website",
            "test applications",
            "debugging",
            "debug",
            "resolve issues",
            "resolve frontend issues",
            "troubleshooting",
            "fix bugs",
            "fix errors"
        ]

        return any(
            SemanticService._contains_keyword(responsibility, term)
            for term in terms
        )

    @staticmethod
    def _is_mobile_only_context(text: str) -> bool:
        """Identify mobile evidence that does not demonstrate web development."""

        mobile_terms = [
            "android", "ios", "flutter",
            "mobile app", "mobile application",
            "android studio", "mobile development"
        ]

        web_terms = [
            "website", "web page", "web application",
            "web development", "html", "css",
            "react.js", "frontend web"
        ]

        has_mobile = any(
            SemanticService._contains_keyword(text, term)
            for term in mobile_terms
        )

        has_web = any(
            SemanticService._contains_keyword(text, term)
            for term in web_terms
        )

        return has_mobile and not has_web

    @staticmethod
    def _is_android_testing_evidence(text: str) -> bool:
        """Do not count Android testing as frontend web testing."""

        android_terms = [
            "android", "android studio",
            "mobile app", "mobile application",
            "flutter", "ios"
        ]

        return any(
            SemanticService._contains_keyword(text, term)
            for term in android_terms
        )

    @staticmethod
    def _extract_project_text(project) -> str:
        """Extract meaningful project and experience details."""

        if hasattr(project, "model_dump"):
            project = project.model_dump()

        if isinstance(project, dict):
            fields = [
                "name",
                "role",
                "company",
                "technologies",
                "description",
                "duration",
            ]

            extracted = []

            for key in fields:
                value = project.get(key)

                if value is None:
                    continue

                if isinstance(value, list):
                    extracted.extend(
                        str(item) for item in value if item
                    )
                else:
                    extracted.append(str(value))

            return " ".join(extracted).strip()

        return str(project).strip()

    @staticmethod
    def _extract_project_evidence(project) -> list[str]:
        """
        Extract individual evidence statements instead of comparing
        an entire project description as one large text block.
        """

        if hasattr(project, "model_dump"):
            project = project.model_dump()

        evidence = []

        if isinstance(project, dict):

            # Project identity and role provide useful context.
            for key in ("name", "role", "company"):
                value = project.get(key)

                if value:
                    evidence.append(str(value).strip())

            # Split descriptions into individual statements.
            description = project.get("description", [])

            if isinstance(description, list):
                description_items = description
            else:
                description_items = [description]

            for item in description_items:

                if not item:
                    continue

                sentences = re.split(
                    r"(?<=[.!?])\s+|[\n;]+",
                    str(item)
                )

                evidence.extend(
                    sentence.strip(" -•\t")
                    for sentence in sentences
                    if sentence.strip(" -•\t")
                )

        else:
            text = str(project).strip()

            sentences = re.split(
                r"(?<=[.!?])\s+|[\n;]+",
                text
            )

            evidence.extend(
                sentence.strip(" -•\t")
                for sentence in sentences
                if sentence.strip(" -•\t")
            )

        # Remove empty and duplicate statements.
        unique_evidence = []
        seen = set()

        for item in evidence:
            normalized = SemanticService._normalize_text(item)

            if normalized and normalized not in seen:
                seen.add(normalized)
                unique_evidence.append(item)

        return unique_evidence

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

    def hybrid_match_responsibilities(
        self,
        projects: list,
        responsibilities: list[str],
        threshold: float = 0.70
    ) -> list[dict]:

        concept_groups = {

            "responsive_design": [
                "responsive",
                "responsiveness",
                "responsive design",
                "mobile friendly",
                "mobile-friendly",
                "mobile responsive",
                "media queries",
                "bootstrap",
                "website layout",
                "layout responsiveness"
            ],

            "html_structure": [
                "html",
                "html5",
                "website structure",
                "web page structure"
            ],

            "css_styling": [
                "css",
                "css3",
                "styling",
                "style web pages",
                "page styling"
            ],

            "javascript_interactivity": [
                "javascript",
                "interactive features",
                "dynamic content",
                "event handling",
                "dom manipulation",
                "interactive functionality",
                "interactive user interface"
            ],

            "react_development": [
                "react",
                "react.js",
                "react components",
                "ui components",
                "reusable components"
            ],

            "user_interface_design": [
                "user interface",
                "user-friendly interface",
                "user friendly interface",
                "mobile-friendly interface",
                "designed interface",
                "interface design",
                "ui design",
                "frontend design",
                "website interfaces"
            ],

            "testing_debugging": [
                "testing",
                "test",
                "test applications",
                "test and debug",
                "testing and debugging",
                "software testing",
                "debugging",
                "debug",
                "debug applications",
                "frontend testing",
                "troubleshooting",
                "error handling"
            ],

            "backend_api": [
                "backend",
                "backend api",
                "rest api",
                "restful api",
                "flask",
                "django",
                "fastapi"
            ],

            "database_integration": [
                "database",
                "database integration",
                "database management",
                "mysql",
                "mongodb",
                "sqlite",
                "sql"
            ]
        }

        # Extract evidence once so it can be reused for each responsibility.
        project_evidence = []

        for project in projects:

            if hasattr(project, "model_dump"):
                project_data = project.model_dump()
            elif isinstance(project, dict):
                project_data = project
            else:
                project_data = {}

            project_name = project_data.get("name")

            project_context = self._extract_project_text(
                project_data
            )

            evidence_items = self._extract_project_evidence(
                project_data
            )

            technologies = project_data.get("technologies", [])

            if isinstance(technologies, str):
                technologies = [technologies]

            technology_context = " ".join(
                str(item) for item in technologies if item
            )

            for evidence_text in evidence_items:
                project_evidence.append({
                    "project": project_name,
                    "text": evidence_text,
                    "context": project_context,
                    "technologies": technology_context
                })

        results = []

        for responsibility in responsibilities:

            required_concepts = []

            # Identify concepts explicitly present in the responsibility.
            for concept, terms in concept_groups.items():

                if any(
                    self._contains_keyword(responsibility, term)
                    for term in terms
                ):
                    required_concepts.append(concept)

            best_score = 0.0
            best_coverage = 0.0
            best_combined_score = 0.0

            best_evidence = None
            best_project = None
            best_keywords = []

            for candidate in project_evidence:

                evidence_text = candidate["text"]
                project_context = candidate["context"]
                technology_context = candidate["technologies"]

                # Technologies support the implementation statement,
                # but cannot independently establish implementation.
                evidence_for_matching = (
                    evidence_text + " " + technology_context
                )

                # A technology name alone is not implementation evidence.
                if self._is_technology_only_evidence(evidence_text):
                    continue

                # Web responsibilities require web-related evidence.
                if self._requires_web_evidence(responsibility):

                    if self._is_mobile_only_context(project_context):
                        continue

                # Android/mobile testing cannot prove frontend web testing.
                if (
                    self._contains_keyword(
                        responsibility,
                        "frontend testing"
                    )
                    or self._contains_keyword(
                        responsibility,
                        "frontend applications"
                    )
                    or self._contains_keyword(
                        responsibility,
                        "web testing"
                    )
                ) and self._is_android_testing_evidence(evidence_text):

                    continue

                # Find explicit concept evidence in this statement.
                matched_concepts = []
                matched_keywords = []

                for concept in required_concepts:

                    concept_matches = [
                        term
                        for term in concept_groups[concept]
                        if self._contains_keyword(
                            evidence_for_matching,
                            term
                        )
                    ]

                    if concept_matches:
                        matched_concepts.append(concept)
                        matched_keywords.extend(concept_matches)

                coverage = (
                    len(matched_concepts) / len(required_concepts)
                    if required_concepts else 0.0
                )

                # Compare individual evidence with the responsibility.
                similarity = self.calculate_similarity(
                    evidence_for_matching,
                    responsibility
                )

                # Combine semantic relevance and explicit evidence.
                combined_score = (
                    similarity * 0.60 + coverage * 0.40
                    if required_concepts
                    else similarity
                )

                if combined_score > best_combined_score:

                    best_combined_score = combined_score
                    best_score = similarity
                    best_coverage = coverage

                    best_evidence = evidence_text
                    best_project = candidate["project"]

                    best_keywords = sorted(
                        set(matched_keywords)
                    )

            requires_explicit_evidence = (
                self._requires_explicit_testing_evidence(responsibility)
            )

            if requires_explicit_evidence and not best_keywords:
                matched = False
            elif required_concepts:
                matched = (
                    best_score >= threshold
                    and best_coverage >= 0.70
                )
            else:
                matched = best_score >= threshold

            print("\n--- RESPONSIBILITY EVIDENCE ---")
            print("Responsibility:", responsibility)
            print("Required concepts:", required_concepts)
            print("Selected project:", best_project)
            print("Selected evidence:", best_evidence)
            print("Evidence keywords:", best_keywords)
            print("Similarity:", best_score)
            print("Coverage:", best_coverage)
            print("Combined score:", best_combined_score)
            print("Final match:", matched)

            results.append({
                "responsibility": responsibility,
                "similarity": best_score,
                "keyword_coverage": round(best_coverage, 4),
                "matched": matched,
                "evidence_keywords": best_keywords,
                "evidence": best_evidence,
                "project": best_project
            })

        return results


semantic_service = SemanticService()
