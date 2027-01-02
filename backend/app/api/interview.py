import json
from datetime import datetime, timedelta, timezone
from typing import Any

from fastapi import APIRouter, Depends, HTTPException
from fastapi.concurrency import run_in_threadpool
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.db.procedure_service import call_procedure, call_procedure_rows
from app.schemas.interview import InterviewAnswerRequest, InterviewCompleteRequest, InterviewStartRequest
from app.services.gemini_service import gemini_service

router = APIRouter(prefix="/api/interview", tags=["Mock Interview"])
INTERVIEW_DURATION_MINUTES = 30
TOTAL_QUESTIONS = 15
_sessions: dict[int, dict[str, Any]] = {}


def _value(result, *keys):
    if not result:
        return None
    for key in keys:
        if result.get(key) is not None:
            return result[key]
    return None


def _id(result, label, *keys):
    value = _value(result, *keys)
    if value is None:
        raise HTTPException(status_code=500, detail=f"{label} did not return an ID.")
    return int(value)


def _datetime(value):
    if value is None:
        return None
    if isinstance(value, str):
        value = datetime.fromisoformat(value)
    if value.tzinfo is None:
        return value.replace(tzinfo=timezone.utc)
    return value.astimezone(timezone.utc)


def _json(value, default=None):
    if value is None:
        return default
    if isinstance(value, dict):
        return value
    try:
        return json.loads(value)
    except (TypeError, ValueError):
        return default


def _build_report(state):
    evaluations = state["evaluations"]
    answered = len(state["answers"])
    def average(key):
        return round(sum(float(item.get(key, 0)) for item in evaluations) / len(evaluations)) if evaluations else 0
    overall = average("score")
    readiness = "Ready" if overall >= 75 else "Developing" if overall >= 50 else "Needs Improvement"
    return {
        "session_id": state["session_id"],
        "overall_score": overall,
        "readiness": readiness,
        "questions_answered": answered,
        "total_questions": state["total_questions"],
        "category_scores": {
            "technical_accuracy": average("technical_accuracy"),
            "communication": average("communication"),
            "depth": average("depth"),
        },
        "strengths": [x for item in evaluations for x in (item.get("strengths") or [])][:10],
        "improvements": [x for item in evaluations for x in (item.get("improvements") or [])][:10],
        "answer_evaluations": state["answers"],
    }


def _load_session(db: Session, session_id: int):
    rows = call_procedure_rows(db, "sp_get_interview_session", session_id)
    if not rows:
        return None
    row = rows[0]
    question_rows = call_procedure_rows(db, "sp_get_interview_questions", session_id)
    questions, answers, evaluations = [], [], []
    for item in question_rows:
        question = {
            "question_id": int(item["question_id"]),
            "question_number": int(item["question_number"]),
            "category": item.get("category"),
            "question_text": item["question_text"],
        }
        questions.append(question)
        if item.get("answer_id") is not None:
            evaluation = _json(item.get("evaluation_data"), {})
            answer = {
                "answer_id": int(item["answer_id"]),
                "question_id": question["question_id"],
                "question_number": question["question_number"],
                "answer_text": item.get("answer_text") or "",
                "evaluation": evaluation,
                "evaluation_id": None,
            }
            answers.append(answer)
            if evaluation:
                evaluations.append(evaluation)
    started_at = _datetime(row.get("started_at"))
    expires_at = _datetime(row.get("expires_at"))
    state = {
        "session_id": int(row["id"]),
        "status": row["status"],
        "started_at": started_at.isoformat() if started_at else None,
        "expires_at": expires_at.isoformat() if expires_at else None,
        "completed_at": _datetime(row.get("completed_at")).isoformat() if row.get("completed_at") else None,
        "duration_minutes": int(row.get("duration_minutes") or INTERVIEW_DURATION_MINUTES),
        "total_questions": int(row.get("total_questions") or TOTAL_QUESTIONS),
        "questions": questions,
        "answers": answers,
        "evaluations": evaluations,
        "resume_analysis": None,
        "job_analysis": None,
    }
    if state["status"] == "pending" and answers:
        # Repair legacy sessions whose answers were saved before status persistence existed.
        if len(answers) >= len(questions) and questions:
            state["status"] = "completed"
            state["completed_at"] = datetime.now(timezone.utc).isoformat()
            call_procedure(db, "sp_update_interview_session", session_id, "completed",
                           started_at.replace(tzinfo=None) if started_at else None,
                           expires_at.replace(tzinfo=None) if expires_at else None,
                           datetime.now(timezone.utc).replace(tzinfo=None))
    if state["status"] == "in_progress" and expires_at and datetime.now(timezone.utc) >= expires_at:
        state["status"] = "expired"
        call_procedure(db, "sp_update_interview_session", session_id, "expired",
                       started_at.replace(tzinfo=None) if started_at else None,
                       expires_at.replace(tzinfo=None), None)
    if state["status"] in ("completed", "expired"):
        state["report"] = _build_report(state)
    _sessions[session_id] = state
    return state


def _get_session(db, session_id):
    return _sessions.get(session_id) or _load_session(db, session_id)


@router.post("/start")
async def start_interview(request: InterviewStartRequest, db: Session = Depends(get_db)):
    result = call_procedure(db, "sp_create_interview_session", request.ats_result_id,
                            INTERVIEW_DURATION_MINUTES, TOTAL_QUESTIONS)
    session_id = _id(result, "Session creation", "session_id", "interview_session_id", "id")
    try:
        generated = await run_in_threadpool(
            gemini_service.generate_interview_questions,
            request.resume_analysis, request.job_analysis, request.matching, TOTAL_QUESTIONS
        )
    except Exception as error:
        raise HTTPException(status_code=502, detail="Gemini interview question generation failed.") from error
    questions = []
    try:
        for question in generated:
            saved = call_procedure(db, "sp_save_interview_question", session_id,
                                   question["question_number"], question["category"], question["question_text"])
            questions.append({**question, "question_id": _id(saved, "Question save", "question_id", "interview_question_id", "id")})
    except Exception as error:
        raise HTTPException(status_code=500, detail="Interview question database operation failed.") from error
    started = datetime.now(timezone.utc)
    expires = started + timedelta(minutes=INTERVIEW_DURATION_MINUTES)
    call_procedure(db, "sp_update_interview_session", session_id, "in_progress",
                   started.replace(tzinfo=None), expires.replace(tzinfo=None), None)
    state = {
        "session_id": session_id, "status": "in_progress",
        "started_at": started.isoformat(), "expires_at": expires.isoformat(),
        "duration_minutes": INTERVIEW_DURATION_MINUTES, "total_questions": TOTAL_QUESTIONS,
        "questions": questions, "answers": [], "evaluations": [],
        "resume_analysis": request.resume_analysis, "job_analysis": request.job_analysis,
    }
    _sessions[session_id] = state
    return {"status": "success", "session": state, "question": questions[0]}


@router.post("/answer")
async def submit_answer(request: InterviewAnswerRequest, db: Session = Depends(get_db)):
    state = _get_session(db, request.session_id)
    if state is None:
        raise HTTPException(status_code=404, detail="Interview session was not found.")
    if state["status"] != "in_progress":
        raise HTTPException(status_code=410, detail="This interview session is not active.")
    answer_text = request.answer_text.strip()
    if not answer_text:
        raise HTTPException(status_code=422, detail="Answer cannot be empty.")
    expires = _datetime(state.get("expires_at"))
    if not expires or datetime.now(timezone.utc) >= expires:
        state["status"] = "expired"
        call_procedure(db, "sp_update_interview_session", request.session_id, "expired",
                       _datetime(state.get("started_at")).replace(tzinfo=None) if state.get("started_at") else None,
                       expires.replace(tzinfo=None) if expires else None, None)
        raise HTTPException(status_code=410, detail="The interview time limit has expired.")
    question = next((q for q in state["questions"] if
                     (request.question_id is not None and q["question_id"] == request.question_id) or
                     (request.question_id is None and request.question_number is not None and q["question_number"] == request.question_number)), None)
    if question is None and request.question_id is None and request.question_number is None:
        question = next((q for q in state["questions"] if q["question_number"] == len(state["answers"]) + 1), None)
    if question is None:
        raise HTTPException(status_code=404, detail="Interview question was not found.")
    if any(a["question_id"] == question["question_id"] for a in state["answers"]):
        raise HTTPException(status_code=409, detail="This question has already been answered.")
    try:
        evaluation = await run_in_threadpool(gemini_service.evaluate_interview_answer,
            question["question_text"], answer_text, question["category"],
            state.get("resume_analysis"), state.get("job_analysis"))
    except Exception as error:
        raise HTTPException(status_code=502, detail="Gemini answer evaluation failed. Please retry.") from error
    try:
        saved = call_procedure(db, "sp_save_interview_answer", question["question_id"], answer_text)
        answer_id = _id(saved, "Answer save", "answer_id", "interview_answer_id", "id")
        eval_saved = call_procedure(db, "sp_save_interview_evaluation", answer_id, json.dumps(evaluation, ensure_ascii=False))
    except Exception as error:
        raise HTTPException(status_code=500, detail="Answer/evaluation database save failed. Refresh the session before retrying.") from error
    answer_record = {"answer_id": answer_id, "question_id": question["question_id"],
                     "question_number": question["question_number"], "answer_text": answer_text,
                     "evaluation": evaluation, "evaluation_id": _value(eval_saved, "evaluation_id", "interview_evaluation_id", "id")}
    state["answers"].append(answer_record)
    state["evaluations"].append(evaluation)
    progress = len(state["answers"])
    next_question = next((q for q in state["questions"] if q["question_number"] == progress + 1), None)
    return {"status": "success", "answer": answer_record, "evaluation": evaluation,
            "progress": progress, "total_questions": state["total_questions"],
            "next_question": next_question, "completed": next_question is None}


@router.get("/session/{session_id}")
async def get_session(session_id: int, db: Session = Depends(get_db)):
    state = _get_session(db, session_id)
    if state is None:
        raise HTTPException(status_code=404, detail="Interview session was not found.")
    expires = _datetime(state.get("expires_at"))
    seconds = max(0, int((expires - datetime.now(timezone.utc)).total_seconds())) if expires else 0
    return {"status": "success", "session": {**state, "seconds_left": seconds}}


@router.post("/complete")
async def complete_interview(request: InterviewCompleteRequest, db: Session = Depends(get_db)):
    state = _get_session(db, request.session_id)
    if state is None:
        raise HTTPException(status_code=404, detail="Interview session was not found.")
    if state["status"] not in ("completed", "expired"):
        state["status"] = "completed"
        state["completed_at"] = datetime.now(timezone.utc).isoformat()
        call_procedure(db, "sp_update_interview_session", request.session_id, "completed",
                       _datetime(state.get("started_at")).replace(tzinfo=None) if state.get("started_at") else None,
                       _datetime(state.get("expires_at")).replace(tzinfo=None) if state.get("expires_at") else None,
                       datetime.now(timezone.utc).replace(tzinfo=None))
    state["report"] = _build_report(state)
    return {"status": "success", "report": state["report"]}


@router.get("/report/{session_id}")
async def get_report(session_id: int, db: Session = Depends(get_db)):
    state = _get_session(db, session_id)
    if state is None:
        raise HTTPException(status_code=404, detail="Interview session was not found.")
    if state["status"] not in ("completed", "expired"):
        raise HTTPException(status_code=409, detail="The interview report is not complete yet.")
    state["report"] = _build_report(state)
    return {"status": "success", "report": state["report"]}
