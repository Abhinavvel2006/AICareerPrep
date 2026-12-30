from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session

from app.schemas.matching import MatchingRequest
from app.services.matching_service import matching_service
from app.db.database import get_db
from app.db.procedure_service import call_procedure

router = APIRouter(
    prefix="/api/matching",
    tags=["Resume-Job Matching"]
)


@router.post("/analyze")
async def analyze_matching(
    request: MatchingRequest,
    db: Session = Depends(get_db)
):
    try:
        # Step 1: Run existing matching algorithm
        result = matching_service.analyze(
            resume_analysis=request.resume_analysis,
            job_analysis=request.job_analysis
        )

        matching_data = result.model_dump()

        # Step 2: Persist ATS result
        db_result = call_procedure(
            db,
            "sp_save_ats_result",
            request.resume_id,
            request.job_requirement_id,
            result.model_dump_json()
        )

        ats_result_id = db_result["ats_result_id"]

        # Step 3: Return response
        return {
            "status": "success",
            "ats_result_id": ats_result_id,
            "resume_id": request.resume_id,
            "job_requirement_id": request.job_requirement_id,
            "matching": matching_data
        }

    except (ValueError, TypeError) as error:
        raise HTTPException(
            status_code=422,
            detail=str(error)
        ) from error

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail="Resume-job matching or database operation failed."
        ) from error
