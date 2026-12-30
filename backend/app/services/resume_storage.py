import uuid

from pathlib import Path
from fastapi import UploadFile

from app.core.config import BASE_DIR


RESUME_STORAGE_DIR = BASE_DIR / "uploads" / "resumes"


async def save_resume_file(file: UploadFile) -> tuple[str, str]:
    """
    Permanently save an uploaded resume.

    Returns:
        original_filename, relative_file_path
    """

    RESUME_STORAGE_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    original_filename = Path(file.filename or "resume").name
    extension = Path(original_filename).suffix.lower()

    if extension not in {".pdf", ".docx"}:
        raise ValueError("Only PDF and DOCX files are supported.")

    # Generate a unique filename to avoid collisions.
    stored_filename = f"{uuid.uuid4().hex}{extension}"

    file_path = RESUME_STORAGE_DIR / stored_filename

    content = await file.read()

    if not content:
        raise ValueError("Uploaded resume is empty.")

    file_path.write_bytes(content)

    relative_path = file_path.relative_to(BASE_DIR).as_posix()

    return original_filename, relative_path
