from fastapi import APIRouter, UploadFile, File, HTTPException, Depends
from pathlib import Path

from sqlalchemy.orm import Session

from app.services.resume_parser import resume_parser
from app.services.gemini_service import gemini_service
from app.services.resume_storage import save_resume_file
from app.db.database import get_db
from app.db.procedure_service import call_procedure

router = APIRouter(prefix="/api/resume", tags=["Resume"])

MAX_FILE_SIZE = 5 * 1024 * 1024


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

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="Maximum file size is 5 MB"
        )

    import tempfile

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
async def analyze_resume(
    file: UploadFile = File(...),
    db: Session = Depends(get_db)
):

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

    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=413,
            detail="Maximum file size is 5 MB"
        )

    # Reset upload position for permanent storage.
    await file.seek(0)

    # Step 1: Permanently save resume.
    try:
        original_filename, relative_path = await save_resume_file(file)

    except ValueError as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        ) from error

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail="Resume file storage failed"
        ) from error

    # Step 2: Extract resume text.
    absolute_path = Path(__file__).resolve().parents[2] / relative_path

    try:
        extracted_text = resume_parser.parse_resume(str(absolute_path))

        if not extracted_text:
            raise HTTPException(
                status_code=422,
                detail="No readable text found in resume"
            )

    except HTTPException:
        raise

    except Exception as error:
        raise HTTPException(
            status_code=422,
            detail="Resume text extraction failed"
        ) from error

    # Step 3: Analyze resume using Gemini.
    try:
        analysis = gemini_service.analyze_resume(extracted_text)
        analysis_data = analysis.model_dump()

    except Exception as error:
        import logging

        logging.exception("Resume AI analysis failed")

        raise HTTPException(
            status_code=502,
            detail=f"Resume AI analysis failed: {type(error).__name__}: {error}"
        ) from error

    # Step 4: Save resume using stored procedure.
    try:
        resume_result = call_procedure(
            db,
            "sp_save_resume",
            original_filename,
            relative_path,
            extracted_text
        )

        resume_id = resume_result["resume_id"]

        # Step 5: Save structured analysis.
        analysis_result = call_procedure(
            db,
            "sp_save_resume_analysis",
            resume_id,
            analysis.model_dump_json()
        )

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail="Resume database operation failed"
        ) from error

    # Step 6: Return API response.
    return {
        "status": "success",
        "resume_id": resume_id,
        "analysis_id": analysis_result["analysis_id"],
        "filename": original_filename,
        "analysis": analysis_data
    }
