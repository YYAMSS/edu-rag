import enum
from datetime import datetime

from sqlalchemy import BigInteger, Integer, String, DateTime, Enum, Text, JSON, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base


class QuestionType(str, enum.Enum):
    single_choice = "single_choice"
    multiple_choice = "multiple_choice"
    true_false = "true_false"
    fill_blank = "fill_blank"
    short_answer = "short_answer"


class Question(Base):
    __tablename__ = "questions"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    document_id: Mapped[int] = mapped_column(
        BigInteger, ForeignKey("documents.id", ondelete="CASCADE"), nullable=False
    )
    question_code: Mapped[str] = mapped_column(String(128), nullable=False, index=True)
    question_type: Mapped[QuestionType] = mapped_column(
        Enum(QuestionType), nullable=False, index=True
    )
    content: Mapped[str] = mapped_column(Text, nullable=False)
    options: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    answer: Mapped[str | None] = mapped_column(Text, nullable=True)
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    course_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    question_bank_name: Mapped[str | None] = mapped_column(
        String(255), nullable=True, index=True
    )
    difficulty: Mapped[int | None] = mapped_column(Integer, nullable=True)
    knowledge_points: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    milvus_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime, server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, server_default=func.now(), onupdate=func.now()
    )

    document: Mapped["Document"] = relationship("Document", backref="questions")  # noqa: F821
