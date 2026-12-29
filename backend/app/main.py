from fastapi import FastAPI
from app.core.config import settings
from app.services.gemini_service import gemini_service
from app.api.resume import router as resume_router
from app.api.job import router as job_router
from app.api.matching import router as matching_router

app = FastAPI(
    title="AI CareerPrep",
    description="AI-powered Resume Analysis and Mock Interview Platform",
    version="1.0.0"
)

@app.get("/")
async def home():
    return {
        "status": "success",
        "message": "AI CareerPrep API is running"
    }

@app.get("/api/health/config")
async def config_health():
    return {
        "gemini_configured": bool(settings.GEMINI_API_KEY),
        "model": settings.GEMINI_MODEL
    }

print("Gemini API Key Loaded:", bool(settings.GEMINI_API_KEY))
print("Gemini Model:", settings.GEMINI_MODEL)

@app.get("/api/ai/test")
async def test_gemini():
    response = gemini_service.generate_response(
        "Introduce AI CareerPrep in one short sentence."
    )

    return {
        "status": "success",
        "ai_response": response
    }

app.include_router(resume_router)
app.include_router(job_router)
app.include_router(matching_router)