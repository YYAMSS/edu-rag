from sqlalchemy import BigInteger, Column, Integer, String, Text

from sqlalchemy.orm import declarative_base

Base = declarative_base()


class Question(Base):
    __tablename__ = "questions"
    __table_args__ = {"keep_existing": True}

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    document_id = Column(BigInteger, nullable=False)
    question_code = Column(String(128), nullable=False)
    question_type = Column(String(32))
    content = Column(Text, nullable=False)
    options = Column(Text)
    knowledge_points = Column(Text)
    answer = Column(Text)
    explanation = Column(Text)
    course_id = Column(BigInteger)
    question_bank_name = Column(String(255))
    difficulty = Column(Integer)
    milvus_id = Column(String(64))
