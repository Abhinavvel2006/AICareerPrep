from fastapi import APIRouter, UploadFile, File, HTTPException
from pathlib import Path
import tempfile

from app.services.resume_parser import resume_parser
from app.services.gemini_service import gemini_service

router = APIRouter(prefix="/api/resume", tags=["Resume"])


@router.post("/upload")
async def upload_resume(file: UploadFile = File(...)):

    extension = Path(file.filename or "").suffix.lower()

    if extension not in [".pdf", ".docx"]:
        raise HTTPException(
            status_code=400,
            detail="Only PDF and DOCX files are supported"
        )

    content = await file.read()

    if not content:
        raise HTTPException(status_code=400, detail="Empty file")

    if len(content) > 5 * 1024 * 1024:
        raise HTTPException(status_code=413, detail="Maximum file size is 5 MB")

    with tempfile.NamedTemporaryFile(
        suffix=extension,
        delete=False
    ) as temp_file:
        temp_file.write(content)
        temp_path = temp_file.name

    try:
        extracted_text = resume_parser.parse_resume(temp_path)

        if not extracted_text:
            raise HTTPException(
                status_code=422,
                detail="No readable text found in resume"
            )

        return {
            "status": "success",
            "filename": file.filename,
            "extracted_text": extracted_text
        }

    finally:
        Path(temp_path).unlink(missing_ok=True)


@router.post("/analyze")
async def analyze_resume(file: UploadFile = File(...)):

    extension = Path(file.filename or "").suffix.lower()

    if extension not in [".pdf", ".docx"]:
        raise HTTPException(
            status_code=400,
            detail="Only PDF and DOCX files are supported"
        )

    content = await file.read()

    if not content:
        raise HTTPException(
            status_code=400,
            detail="Empty file"
        )

    if len(content) > 5 * 1024 * 1024:
        raise HTTPException(
            status_code=413,
            detail="Maximum file size is 5 MB"
        )

    with tempfile.NamedTemporaryFile(
        suffix=extension,
        delete=False
    ) as temp_file:
        temp_file.write(content)
        temp_path = temp_file.name

    try:
        # Step 1: Extract resume text
        extracted_text = resume_parser.parse_resume(temp_path)

        if not extracted_text:
            raise HTTPException(
                status_code=422,
                detail="No readable text found in resume"
            )

        # Step 2: Analyze resume using Gemini
        try:
            analysis = gemini_service.analyze_resume(extracted_text)

        except Exception as error:
            raise HTTPException(
                status_code=502,
                detail=f"Resume AI analysis failed: {str(error)}"
            ) from error

        # Step 3: Return structured resume data
        return {
            "status": "success",
            "filename": file.filename,
            "analysis": analysis.model_dump()
        }

    finally:
        Path(temp_path).unlink(missing_ok=True)

