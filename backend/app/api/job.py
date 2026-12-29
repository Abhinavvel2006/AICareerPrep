from pathlib import Path
import tempfile

from fastapi import APIRouter, File, Form, HTTPException, UploadFile

from ..services.job_parser import job_parser
from ..services.gemini_service import gemini_service

router = APIRouter(prefix="/api/job", tags=["Job Description"])


@router.post("/analyze")
async def analyze_job_description(
    file: UploadFile | None = File(default=None),
    text: str | None = Form(default=None)
):
    # Require exactly one input
    has_file = file is not None
    has_text = bool(text and text.strip())

    if has_file == has_text:
        raise HTTPException(
            status_code=400,
            detail="Provide either a job description file or pasted text."
        )

    job_text = ""

    # Option 1: Uploaded PDF or DOCX
    if file is not None:
        extension = Path(file.filename or "").suffix.lower()

        if extension not in [".pdf", ".docx"]:
            raise HTTPException(
                status_code=400,
                detail="Only PDF and DOCX files are supported."
            )

        content = await file.read()

        if not content:
            raise HTTPException(status_code=400, detail="Empty file.")

        if len(content) > 5 * 1024 * 1024:
            raise HTTPException(
                status_code=413,
                detail="Maximum file size is 5 MB."
            )

        temp_path = None

        try:
            with tempfile.NamedTemporaryFile(
                suffix=extension, delete=False
            ) as temp_file:
                temp_file.write(content)
                temp_path = temp_file.name

            job_text = job_parser.parse_job(temp_path)

        except Exception as error:
            raise HTTPException(
                status_code=422,
                detail=f"Could not extract job description: {error}"
            ) from error

        finally:
            if temp_path:
                Path(temp_path).unlink(missing_ok=True)

    # Option 2: Pasted job description
    else:
        job_text = text.strip()

        if len(job_text) > 100_000:
            raise HTTPException(
                status_code=413,
                detail="Job description text is too long."
            )

    if not job_text.strip():
        raise HTTPException(
            status_code=422,
            detail="No readable job description text found."
        )

    # Analyze using Gemini
    try:
        analysis = gemini_service.analyze_job_description(job_text)

        return {
            "status": "success",
            "analysis": analysis.model_dump()
        }

    except Exception as error:
        raise HTTPException(
            status_code=502,
            detail="Job description analysis failed. Please try again."
        ) from error