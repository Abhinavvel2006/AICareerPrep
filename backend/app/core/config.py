from pathlib import Path

from pydantic_settings import BaseSettings, SettingsConfigDict

from app.core.ocr_config import configure_tesseract

configure_tesseract()

# Locate backend/.env independently of the terminal's working directory
BASE_DIR = Path(__file__).resolve().parents[2]
ENV_FILE = BASE_DIR / ".env"


class Settings(BaseSettings):
    GEMINI_API_KEY: str
    GEMINI_MODEL: str

    DB_HOST: str = "localhost"
    DB_PORT: int = 3306
    DB_USER: str = "root"
    DB_PASSWORD: str
    DB_NAME: str = "careerprep_db"

    model_config = SettingsConfigDict(
        env_file=ENV_FILE,
        env_file_encoding="utf-8",
        extra="ignore"
    )


settings = Settings()
