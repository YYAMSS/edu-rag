from sqlalchemy import BigInteger, Column, Integer, String, Text

from sqlalchemy.orm import declarative_base

Base = declarative_base()


class Chunk(Base):
    __tablename__ = "chunks"
    __table_args__ = {"keep_existing": True}

    id = Column(BigInteger, primary_key=True, autoincrement=True)
    document_id = Column(BigInteger, nullable=False)
    chunk_index = Column(Integer, nullable=False)
    item_name = Column(String(255), nullable=False)
    chunk_text = Column(Text, nullable=False)
    char_start = Column(Integer)
    char_end = Column(Integer)
    milvus_id = Column(String(64))
    embedding_status = Column(String(20), default="pending")
