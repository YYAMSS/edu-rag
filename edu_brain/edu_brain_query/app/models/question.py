from sqlalchemy import BigInteger, Integer, String, Text, JSON
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column


class QueryBase(DeclarativeBase):
    pass


class Question(QueryBase):
    __tablename__ = "questions"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    document_id: Mapped[int] = mapped_column(BigInteger, nullable=False)
    question_code: Mapped[str] = mapped_column(String(128), nullable=False)
    question_type: Mapped[str | None] = mapped_column(String(32), nullable=True)
    content: Mapped[str] = mapped_column(Text, nullable=False)
    options: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    answer: Mapped[str | None] = mapped_column(Text, nullable=True)
    explanation: Mapped[str | None] = mapped_column(Text, nullable=True)
    course_id: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    question_bank_name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    difficulty: Mapped[int | None] = mapped_column(Integer, nullable=True)
    knowledge_points: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    milvus_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
