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
}


def call_procedure(
    db: Session,
    procedure_name: str,
    *parameters
):
    if procedure_name not in PROCEDURES:
        raise ValueError("Stored procedure is not authorized.")

    expected_count = PROCEDURES[procedure_name]

    if len(parameters) != expected_count:
        raise ValueError(
            f"{procedure_name} expects {expected_count} parameters."
        )

    placeholders = ", ".join(
        f":p{i}" for i in range(len(parameters))
    )

    query = text(
        f"CALL {procedure_name}({placeholders})"
    )

    params = {
        f"p{i}": value
        for i, value in enumerate(parameters)
    }

    try:
        result = db.execute(query, params)
        row = result.fetchone()

        data = dict(row._mapping) if row else None

        result.close()
        db.commit()

        return data

    except Exception:
        db.rollback()
        raise