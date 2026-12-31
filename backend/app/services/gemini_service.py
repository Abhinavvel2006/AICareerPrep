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

    def generate_interview_questions(
        self,
        resume_analysis: dict | None,
        job_analysis: dict | None,
        matching: dict | None,
        total_questions: int = 15,
    ) -> list[dict]:
        prompt = f"""
Generate exactly {total_questions} mock interview questions for the candidate.

Use the candidate and job context below. Mix technical, project, role-specific,
problem-solving, and behavioral questions. Do not repeat questions.

Return valid JSON with this exact structure:
{{
  "questions": [
    {{
      "question_number": 1,
      "category": "Technical",
      "question_text": "Question text"
    }}
  ]
}}

Rules:
- Return exactly {total_questions} questions.
- Number questions from 1 through {total_questions}.
- Categories must be concise labels such as Technical, Project, Role-specific,
  Problem-solving, or Behavioral.
- Make questions specific to the supplied resume and job context.
- Do not include answers, Markdown, or code fences.

RESUME ANALYSIS:
{json.dumps(resume_analysis or {}, ensure_ascii=False)}

JOB ANALYSIS:
{json.dumps(job_analysis or {}, ensure_ascii=False)}

MATCHING DATA:
{json.dumps(matching or {}, ensure_ascii=False)}
"""
        response = self.client.models.generate_content(
            model=self.model,
            contents=prompt,
            config={"response_mime_type": "application/json"},
        )

        if not response.text:
            raise ValueError("Gemini returned no interview questions")

        try:
            data = json.loads(response.text)
            questions = data.get("questions")
            if not isinstance(questions, list) or len(questions) != total_questions:
                raise ValueError(
                    f"Gemini returned {len(questions) if isinstance(questions, list) else 0} "
                    f"questions instead of {total_questions}"
                )

            normalized = []
            for index, item in enumerate(questions, start=1):
                if not isinstance(item, dict):
                    raise ValueError("Gemini returned an invalid interview question")
                text = str(item.get("question_text", "")).strip()
                if not text:
                    raise ValueError("Gemini returned an empty interview question")
                normalized.append({
                    "question_number": index,
                    "category": str(item.get("category") or "General").strip(),
                    "question_text": text,
                })
            return normalized
        except json.JSONDecodeError as error:
            raise ValueError("Interview question generation returned invalid JSON") from error

    def evaluate_interview_answer(
        self,
        question_text: str,
        answer_text: str,
        category: str,
        resume_analysis: dict | None = None,
        job_analysis: dict | None = None,
    ) -> dict:
        prompt = f"""
Evaluate the candidate's answer to a mock interview question.

Return valid JSON with this exact structure:
{{
  "score": 75,
  "technical_accuracy": 75,
  "communication": 75,
  "depth": 75,
  "strengths": ["Strength"],
  "improvements": ["Improvement"],
  "model_answer": "A concise strong answer",
  "feedback": "Overall feedback"
}}

Rules:
- Return integer scores from 0 through 100.
- Base evaluation only on the answer and relevant context.
- Be constructive and specific.
- Do not include Markdown or code fences.

CATEGORY:
{category}

QUESTION:
{question_text}

CANDIDATE ANSWER:
{answer_text}

RESUME CONTEXT:
{json.dumps(resume_analysis or {}, ensure_ascii=False)}

JOB CONTEXT:
{json.dumps(job_analysis or {}, ensure_ascii=False)}
"""
        response = self.client.models.generate_content(
            model=self.model,
            contents=prompt,
            config={"response_mime_type": "application/json"},
        )

        if not response.text:
            raise ValueError("Gemini returned no answer evaluation")

        try:
            data = json.loads(response.text)
            evaluation = {
                "score": max(0, min(100, int(data.get("score", 0)))),
                "technical_accuracy": max(0, min(100, int(data.get("technical_accuracy", 0)))),
                "communication": max(0, min(100, int(data.get("communication", 0)))),
                "depth": max(0, min(100, int(data.get("depth", 0)))),
                "strengths": data.get("strengths") if isinstance(data.get("strengths"), list) else [],
                "improvements": data.get("improvements") if isinstance(data.get("improvements"), list) else [],
                "model_answer": str(data.get("model_answer") or "").strip(),
                "feedback": str(data.get("feedback") or "").strip(),
            }
            return evaluation
        except (json.JSONDecodeError, TypeError, ValueError) as error:
            raise ValueError("Answer evaluation returned invalid structured data") from error

gemini_service = GeminiService()
