from fastapi import APIRouter, HTTPException

from ..schemas.matching import MatchingRequest
from ..services.matching_service import matching_service

router = APIRouter(
    prefix="/api/matching",
    tags=["Resume-Job Matching"]
)


@router.post("/analyze")
async def analyze_matching(request: MatchingRequest):

    try:
        result = matching_service.analyze(
            resume_analysis=request.resume_analysis,
            job_analysis=request.job_analysis
        )

        return {
            "status": "success",
            "matching": result.model_dump()
        }

    except (ValueError, TypeError) as error:
        raise HTTPException(
            status_code=422,
            detail=str(error)
        ) from error

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail="Resume-job matching failed."
        ) from error
