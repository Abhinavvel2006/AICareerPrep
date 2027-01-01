import json

from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from fastapi.concurrency import run_in_threadpool
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.procedure_service import call_procedure
from app.schemas.interview import (
    InterviewAnswerRequest,
    InterviewCompleteRequest,
    InterviewStartRequest,
)
from app.services.gemini_service import gemini_service



router = APIRouter(prefix="/api/interview", tags=["Mock Interview"])

INTERVIEW_DURATION_MINUTES = 30
TOTAL_QUESTIONS = 15
_sessions: dict[int, dict[str, Any]] = {}


def _session_id(result: dict[str, Any] | None) -> int:
    if not result:
        raise HTTPException(status_code=500, detail="Interview session creation returned no result.")
    for key in ("session_id", "interview_session_id", "id"):
        if result.get(key) is not None:
            return int(result[key])
    raise HTTPException(status_code=500, detail="Interview session creation did not return a session ID.")


def _question_id(result: dict[str, Any] | None) -> int:
    if not result:
        raise HTTPException(status_code=500, detail="Interview question save returned no result.")
    for key in ("question_id", "interview_question_id", "id"):
        if result.get(key) is not None:
            return int(result[key])
    raise HTTPException(status_code=500, detail="Interview question save did not return a question ID.")


def _answer_id(result: dict[str, Any] | None) -> int:
    if not result:
        raise HTTPException(status_code=500, detail="Interview answer save returned no result.")
    for key in ("answer_id", "interview_answer_id", "id"):
        if result.get(key) is not None:
            return int(result[key])
    raise HTTPException(status_code=500, detail="Interview answer save did not return an answer ID.")


@router.post("/start")
async def start_interview(
    request: InterviewStartRequest,
    db: Session = Depends(get_db),
):
    try:
        session_result = call_procedure(
            db,
            "sp_create_interview_session",
            request.ats_result_id,
            INTERVIEW_DURATION_MINUTES,
            TOTAL_QUESTIONS,
        )
        session_id = _session_id(session_result)
    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail="Interview session database operation failed.",
        ) from error

    try:
        questions = gemini_service.generate_interview_questions(
            request.resume_analysis,
            request.job_analysis,
            request.matching,
            TOTAL_QUESTIONS,
        )
    except (ValueError, TypeError) as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    except Exception as error:
        raise HTTPException(
            status_code=502,
            detail="Gemini interview question generation failed.",
        ) from error

    persisted_questions = []
    try:
        for question in questions:
            result = call_procedure(
                db,
                "sp_save_interview_question",
                session_id,
                question["question_number"],
                question["category"],
                question["question_text"],
            )
            persisted = {
                **question,
                "question_id": _question_id(result),
            }
            persisted_questions.append(persisted)
    except HTTPException:
        raise
    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail="Interview question database operation failed.",
        ) from error

    started_at = datetime.now(timezone.utc)
    expires_at = started_at + timedelta(minutes=INTERVIEW_DURATION_MINUTES)
    state = {
        "session_id": session_id,
        "status": "in_progress",
        "started_at": started_at.isoformat(),
        "expires_at": expires_at.isoformat(),
        "duration_minutes": INTERVIEW_DURATION_MINUTES,
        "total_questions": TOTAL_QUESTIONS,
        "questions": persisted_questions,
        "answers": [],
        "evaluations": [],
        "resume_analysis": request.resume_analysis,
        "job_analysis": request.job_analysis,
    }
    _sessions[session_id] = state

    first_question = persisted_questions[0]
    return {
        "status": "success",
        "session": state,
        "question": first_question,
    }


@router.post("/answer")
async def submit_answer(
    request: InterviewAnswerRequest,
    db: Session = Depends(get_db),
):
    state = _sessions.get(request.session_id)

    if state is None:
        raise HTTPException(
            status_code=404,
            detail="Interview session is not available.",
        )

    answer_text = request.answer_text.strip()

    if not answer_text:
        raise HTTPException(
            status_code=422,
            detail="Answer cannot be empty.",
        )

    expires_at = datetime.fromisoformat(state["expires_at"])

    if datetime.now(timezone.utc) >= expires_at:
        state["status"] = "expired"
        raise HTTPException(
            status_code=410,
            detail="The interview time limit has expired.",
        )

    questions = state["questions"]

    # Identify the requested question.
    if request.question_id is not None:
        question = next(
            (
                item for item in questions
                if item["question_id"] == request.question_id
            ),
            None,
        )
    elif request.question_number is not None:
        question = next(
            (
                item for item in questions
                if item["question_number"] == request.question_number
            ),
            None,
        )
    else:
        next_number = len(state["answers"]) + 1
        question = next(
            (
                item for item in questions
                if item["question_number"] == next_number
            ),
            None,
        )

    if question is None:
        raise HTTPException(
            status_code=404,
            detail="Interview question was not found.",
        )

    # Prevent duplicate submissions.
    if any(
        item["question_id"] == question["question_id"]
        for item in state["answers"]
    ):
        raise HTTPException(
            status_code=409,
            detail="This question has already been answered.",
        )

    # STEP 1: Evaluate before saving the answer.
    try:
        evaluation = await run_in_threadpool(
            gemini_service.evaluate_interview_answer,
            question["question_text"],
            answer_text,
            question["category"],
            state.get("resume_analysis"),
            state.get("job_analysis"),
        )

    except Exception as error:
        raise HTTPException(
            status_code=502,
            detail="Gemini answer evaluation failed. Please retry.",
        ) from error

    # STEP 2: Save answer after successful evaluation.
    try:
        answer_result = call_procedure(
            db,
            "sp_save_interview_answer",
            question["question_id"],
            answer_text,
        )

        answer_id = _answer_id(answer_result)

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail="Interview answer database operation failed.",
        ) from error

    # STEP 3: Save evaluation.
    try:
        evaluation_result = call_procedure(
            db,
            "sp_save_interview_evaluation",
            answer_id,
            json.dumps(evaluation, ensure_ascii=False),
        )

        evaluation_id = None

        if evaluation_result:
            evaluation_id = evaluation_result.get(
                "evaluation_id",
                evaluation_result.get(
                    "interview_evaluation_id",
                    evaluation_result.get("id"),
                ),
            )

    except Exception as error:
        raise HTTPException(
            status_code=500,
            detail=(
                "Answer was saved, but evaluation could not be "
                "saved. Database recovery is required."
            ),
        ) from error

    # STEP 4: Update active session only after DB operations succeed.
    answer_record = {
        "answer_id": answer_id,
        "question_id": question["question_id"],
        "question_number": question["question_number"],
        "answer_text": answer_text,
        "evaluation": evaluation,
        "evaluation_id": evaluation_id,
    }

    state["answers"].append(answer_record)
    state["evaluations"].append(evaluation)

    progress = len(state["answers"])

    next_question = next(
        (
            item for item in questions
            if item["question_number"] == progress + 1
        ),
        None,
    )

    return {
        "status": "success",
        "answer": answer_record,
        "evaluation": evaluation,
        "progress": progress,
        "total_questions": TOTAL_QUESTIONS,
        "next_question": next_question,
        "completed": next_question is None,
    }


@router.get("/session/{session_id}")
async def get_session(session_id: int):
    state = _sessions.get(session_id)
    if state is None:
        raise HTTPException(status_code=404, detail="Interview session is not available.")
    expires_at = datetime.fromisoformat(state["expires_at"])
    seconds_left = max(
        0,
        int((expires_at - datetime.now(timezone.utc)).total_seconds()),
    )
    if seconds_left == 0 and state["status"] == "in_progress":
        state["status"] = "expired"
    return {
        "status": "success",
        "session": {
            **state,
            "seconds_left": seconds_left,
        },
    }


@router.post("/complete")
async def complete_interview(request: InterviewCompleteRequest):
    state = _sessions.get(request.session_id)
    if state is None:
        raise HTTPException(status_code=404, detail="Interview session is not available.")

    evaluations = state["evaluations"]
    answered = len(state["answers"])
    if answered:
        overall_score = round(
            sum(float(item["score"]) for item in evaluations) / answered
        )
        communication = round(
            sum(float(item["communication"]) for item in evaluations) / answered
        )
        technical_accuracy = round(
            sum(float(item["technical_accuracy"]) for item in evaluations) / answered
        )
        depth = round(
            sum(float(item["depth"]) for item in evaluations) / answered
        )
    else:
        overall_score = communication = technical_accuracy = depth = 0

    if overall_score >= 75:
        readiness = "Ready"
    elif overall_score >= 50:
        readiness = "Developing"
    else:
        readiness = "Needs Improvement"

    state["status"] = "completed"
    state["completed_at"] = datetime.now(timezone.utc).isoformat()
    report = {
        "session_id": request.session_id,
        "overall_score": overall_score,
        "readiness": readiness,
        "questions_answered": answered,
        "total_questions": TOTAL_QUESTIONS,
        "category_scores": {
            "technical_accuracy": technical_accuracy,
            "communication": communication,
            "depth": depth,
        },
        "strengths": [
            strength
            for item in evaluations
            for strength in item["strengths"]
        ][:10],
        "improvements": [
            improvement
            for item in evaluations
            for improvement in item["improvements"]
        ][:10],
        "answer_evaluations": state["answers"],
    }
    state["report"] = report
    return {
        "status": "success",
        "report": report,
    }


@router.get("/report/{session_id}")
async def get_report(session_id: int):
    state = _sessions.get(session_id)
    if state is None:
        raise HTTPException(status_code=404, detail="Interview session is not available.")
    if "report" not in state:
        raise HTTPException(status_code=409, detail="The interview report is not complete yet.")
    return {
        "status": "success",
        "report": state["report"],
    }
