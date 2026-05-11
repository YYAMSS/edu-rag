from sqlalchemy import BigInteger, Column, DateTime, Integer, String, Text

from sqlalchemy.orm import declarative_base

Base = declarative_base()


class Project(Base):
    __tablename__ = "projects"
    __table_args__ = {"keep_existing": True}

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    project_name = Column(String(255), nullable=False)
    description = Column(Text)
    course_id = Column(BigInteger)
    created_at = Column(DateTime)
