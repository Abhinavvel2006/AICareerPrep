
from pathlib import Path
import tempfile

from fastapi import (
    APIRouter,
    File,
    Form,
    HTTPException,
    UploadFile,
    Depends,
)

from sqlalchemy.orm import Session

from app.services.job_parser import job_parser
from app.services.gemini_service import gemini_service
from app.db.database import get_db
from app.db.procedure_service import call_procedure


router = APIRouter(prefix="/api/job", tags=["Job Description"])

MAX_FILE_SIZE = 5 * 1024 * 1024
MAX_TEXT_LENGTH = 100_000


@router.post("/analyze")
async def analyze_job_description(
    file: UploadFile | None = File(default=None),
    text: str | None = Form(default=None),
    db: Session = Depends(get_db),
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
    source_filename = "pasted_text"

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
            raise HTTPException(
                status_code=400,
                detail="Empty file."
            )

        if len(content) > MAX_FILE_SIZE:
            raise HTTPException(
                status_code=413,
                detail="Maximum file size is 5 MB."
            )

        source_filename = Path(file.filename or "job_description").name
        temp_path = None

        try:
            with tempfile.NamedTemporaryFile(
                suffix=extension,
                delete=False
            ) as temp_file:
                temp_file.write(content)
                temp_path = temp_file.name

            job_text = job_parser.parse_job(temp_path)

        except Exception as error:
            raise HTTPException(
                status_code=422,
                detail="Could not extract job description."
            ) from error

        finally:
            if temp_path:
                Path(temp_path).unlink(missing_ok=True)

    # Option 2: Pasted job description
    else:
        job_text = text.strip()

        if len(job_text) > MAX_TEXT_LENGTH:
            raise HTTPException(
                status_code=413,
                detail="Job description text is too long."
            )

    if not job_text.strip():
        raise HTTPException(
            status_code=422,
            detail="No readable job description text found."
        )

    # Step 1: Analyze using Gemini
    try:
        analysis = gemini_service.analyze_job_description(job_text)
        analysis_data = analysis.model_dump()

    except Exception as error:
        import logging

        logging.exception("Job description analysis failed")

        raise HTTPException(
        status_code=502,
        detail=f"Job description analysis failed: {type(error).__name__}: {error}"
        ) from error

    # Step 2: Extract job metadata
    job_info = analysis_data.get("job_info", {})

    job_title = job_info.get("job_title")
    company = job_info.get("company")

    # Step 3: Save using the stored procedure
    try:
        result = call_procedure(
            db,
            "sp_save_job_requirement",
            job_title,
            company,
            source_filename,
            job_text,
        )

        job_requirement_id = result["job_requirement_id"]

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail="Job requirement database operation failed."
        ) from error

    # Step 4: Return API response
    return {
        "status": "success",
        "job_requirement_id": job_requirement_id,
        "filename": source_filename,
        "analysis": analysis_data,
    }
