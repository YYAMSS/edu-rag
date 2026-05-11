from sqlalchemy import BigInteger, Column, DateTime, Integer, String, Text

from sqlalchemy.orm import declarative_base

Base = declarative_base()


class Course(Base):
    __tablename__ = "courses"
    __table_args__ = {"keep_existing": True}

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    course_name = Column(String(255), nullable=False)
    course_code = Column(String(128))
    description = Column(Text)
    target_audience = Column(String(255))
    chapter_count = Column(Integer, default=0)
    created_at = Column(DateTime)
