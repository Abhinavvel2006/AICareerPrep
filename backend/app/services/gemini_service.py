import json

from google import genai
from pydantic import ValidationError

from ..core.config import settings
from ..schemas.resume import ResumeAnalysis
from ..schemas.job import JobDescription


class GeminiService:

    def __init__(self):
        self.client = genai.Client(
            api_key=settings.GEMINI_API_KEY
        )
        self.model = settings.GEMINI_MODEL

    def generate_response(self, prompt: str) -> str:
        response = self.client.models.generate_content(
            model=self.model,
            contents=prompt
        )

        return response.text or ""

    def analyze_resume(self, resume_text: str) -> ResumeAnalysis:

        prompt = f"""
You are an expert resume information extraction system.

Extract information from the resume below and return valid JSON.

RULES:
1. Extract only information explicitly supported by the resume.
2. Do not invent missing information.
3. Use null for unavailable personal or descriptive fields.
4. Use empty arrays when no information is available.
5. Keep skills in their appropriate categories.
6. Preserve project names, technologies and descriptions.
7. Do not calculate ATS scores.
8. Return JSON only, without Markdown code fences.

Use this JSON structure:

{{
    "personal_info": {{
        "name": null,
        "email": null,
        "phone": null,
        "location": null,
        "portfolio": null,
        "linkedin": null,
        "github": null
    }},
    "professional_summary": null,
    "skills": {{
        "programming_languages": [],
        "frontend": [],
        "backend": [],
        "databases": [],
        "tools": [],
        "soft_skills": [],
        "other": []
    }},
    "experience": [
        {{
            "role": null,
            "company": null,
            "duration": null,
            "description": []
        }}
    ],
    "education": [
        {{
            "degree": null,
            "institution": null,
            "duration": null,
            "description": null
        }}
    ],
    "projects": [
        {{
            "name": null,
            "technologies": [],
            "description": [],
            "url": null
        }}
    ],
    "certifications": [],
    "languages": [],
    "hobbies": []
}}

RESUME TEXT:
{resume_text}
"""

        response = self.client.models.generate_content(
            model=self.model,
            contents=prompt,
            config={
                "response_mime_type": "application/json"
            }
        )

        if not response.text:
            raise ValueError("Gemini returned an empty response")

        try:
            data = json.loads(response.text)
            return ResumeAnalysis.model_validate(data)

        except (json.JSONDecodeError, ValidationError) as error:
            raise ValueError(
                f"Resume analysis returned invalid structured data: {error}"
            ) from error

    def analyze_job_description(self, job_text: str) -> JobDescription:
        prompt = f"""
        Analyze the following job description and extract its information.

        Return valid JSON using exactly this structure:

        {{
            "job_info": {{
            "job_title": null,
            "company": null,
            "location": null,
            "employment_type": null,
            "experience_required": null,
            "salary_range": null
            }},
            "summary": null,
            "responsibilities": [],
            "qualifications": [],
            "skills": {{
                "required": [],
                "preferred": [],
                "tools_and_technologies": [],
                "soft_skills": []
            }},
            "benefits": []
        }}
     Rules:
    - Extract information only from the provided job description.
    - Do not invent missing information.
    - Use null for missing individual fields.
    - Use empty arrays when information is unavailable.
    - Separate mandatory skills from preferred skills.
    - Keep responsibilities and qualifications concise.
    - Return JSON only.

    SKILL EXTRACTION RULES:

- Extract individual technical skills separately.
- Never combine multiple skills into one sentence.
- Remove descriptive prefixes such as "Knowledge of",
  "Understanding of", and "Familiarity with".
- Split grouped technologies into individual entries.
- Preserve the distinction between required and preferred skills.
- Use canonical technology names where possible.
- Do not invent skills that are not present in the job description.

    JOB DESCRIPTION:{job_text}
    """

        response = self.client.models.generate_content(
            model=self.model,
            contents=prompt,
            config={"response_mime_type": "application/json"}
        )

        if not response.text:
            raise ValueError("Gemini returned an empty response")

        try:
            data = json.loads(response.text)
            return JobDescription.model_validate(data)

        except (json.JSONDecodeError, ValidationError) as error:
            raise ValueError(
                f"Job description analysis returned invalid structured data: {error}"
            ) from error

gemini_service = GeminiService()
