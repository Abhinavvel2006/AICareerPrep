from datetime import datetime

from sqlalchemy import DateTime, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base


class JobRequirement(Base):
    __tablename__ = "job_requirements"

    id: Mapped[int] = mapped_column(
        Integer, primary_key=True, index=True
    )

    job_title: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )

    company: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )

    source_filename: Mapped[str | None] = mapped_column(
        String(255), nullable=True
    )

    description_text: Mapped[str] = mapped_column(
        Text, nullable=False
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime,
        server_default=func.now(),
        nullable=False
    )