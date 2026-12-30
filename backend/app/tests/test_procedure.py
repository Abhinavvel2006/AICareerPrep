import sys
sys.path.insert(0, "backend")

from app.db.database import SessionLocal
from app.db.procedure_service import call_procedure


db = SessionLocal()

try:
    result = call_procedure(
        db,
        "sp_save_resume",
        "python_test_resume.pdf",
        "uploads/resumes/python_test_resume.pdf",
        "Python, FastAPI, MySQL and React"
    )

    print("Stored procedure executed successfully!")
    print("Result:", result)

except Exception as error:
    print("Procedure execution failed:", error)

finally:
    db.close()