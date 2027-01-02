from sqlalchemy import text
from sqlalchemy.orm import Session

PROCEDURES = {
    "sp_save_resume": 3,
    "sp_save_resume_analysis": 2,
    "sp_save_job_requirement": 4,
    "sp_save_ats_result": 3,
    "sp_create_interview_session": 3,
    "sp_save_interview_question": 4,
    "sp_save_interview_answer": 2,
    "sp_save_interview_evaluation": 2,
    "sp_get_interview_session": 1,
    "sp_get_interview_questions": 1,
    "sp_update_interview_session": 5,
}


def _execute_procedure(db: Session, procedure_name: str, parameters):
    if procedure_name not in PROCEDURES:
        raise ValueError("Stored procedure is not authorized.")
    if len(parameters) != PROCEDURES[procedure_name]:
        raise ValueError(f"{procedure_name} expects {PROCEDURES[procedure_name]} parameters.")
    placeholders = ", ".join(f":p{i}" for i in range(len(parameters)))
    query = text(f"CALL {procedure_name}({placeholders})")
    return db.execute(query, {f"p{i}": value for i, value in enumerate(parameters)})


def call_procedure(db: Session, procedure_name: str, *parameters):
    try:
        result = _execute_procedure(db, procedure_name, parameters)
        row = result.fetchone()
        data = dict(row._mapping) if row else None
        result.close()
        db.commit()
        return data
    except Exception:
        db.rollback()
        raise


def call_procedure_rows(db: Session, procedure_name: str, *parameters):
    try:
        result = _execute_procedure(db, procedure_name, parameters)
        rows = [dict(row._mapping) for row in result.fetchall()]
        result.close()
        db.commit()
        return rows
    except Exception:
        db.rollback()
        raise
