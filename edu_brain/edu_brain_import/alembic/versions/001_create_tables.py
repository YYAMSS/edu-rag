"""Create initial tables

Revision ID: 001
Revises:
Create Date: 2026-05-09
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


revision: str = "001"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    op.create_table(
        "ingestion_tasks",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("task_name", sa.String(255), nullable=False),
        sa.Column("created_by", sa.BigInteger(), nullable=False),
        sa.Column("status", sa.Enum("pending", "processing", "partial_success", "success", "failed"), nullable=False, server_default="pending"),
        sa.Column("total_files", sa.Integer(), server_default="0"),
        sa.Column("success_files", sa.Integer(), server_default="0"),
        sa.Column("failed_files", sa.Integer(), server_default="0"),
        sa.Column("retry_files", sa.Integer(), server_default="0"),
        sa.Column("error_log", sa.JSON(), nullable=True),
        sa.Column("started_at", sa.DateTime(), nullable=True),
        sa.Column("completed_at", sa.DateTime(), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_status", "ingestion_tasks", ["status"])
    op.create_index("idx_created_by", "ingestion_tasks", ["created_by"])

    op.create_table(
        "documents",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("task_id", sa.BigInteger(), sa.ForeignKey("ingestion_tasks.id", ondelete="CASCADE"), nullable=False),
        sa.Column("file_name", sa.String(500), nullable=False),
        sa.Column("file_type", sa.Enum("pdf", "word", "ppt", "markdown"), nullable=False),
        sa.Column("file_size", sa.BigInteger(), nullable=False),
        sa.Column("minio_path", sa.String(1000), nullable=False),
        sa.Column("minio_url", sa.String(1000), nullable=True),
        sa.Column("converted_path", sa.String(1000), nullable=True),
        sa.Column("content_type", sa.Enum("course_intro", "doc_fragment", "project_material", "question"), nullable=False),
        sa.Column("course_id", sa.BigInteger(), nullable=True),
        sa.Column("project_id", sa.BigInteger(), nullable=True),
        sa.Column("chapter_name", sa.String(255), nullable=True),
        sa.Column("question_bank_name", sa.String(255), nullable=True),
        sa.Column("source_path", sa.String(1000), nullable=True),
        sa.Column("parse_status", sa.Enum("pending", "converting", "chunking", "extracting", "embedding", "success", "failed", "retrying"), nullable=False, server_default="pending"),
        sa.Column("parse_error", sa.Text(), nullable=True),
        sa.Column("retry_count", sa.Integer(), server_default="0"),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_task_id", "documents", ["task_id"])
    op.create_index("idx_file_type", "documents", ["file_type"])
    op.create_index("idx_content_type", "documents", ["content_type"])
    op.create_index("idx_parse_status", "documents", ["parse_status"])

    op.create_table(
        "chunks",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("document_id", sa.BigInteger(), sa.ForeignKey("documents.id", ondelete="CASCADE"), nullable=False),
        sa.Column("chunk_index", sa.Integer(), nullable=False),
        sa.Column("item_name", sa.String(255), nullable=False),
        sa.Column("chunk_text", sa.Text(), nullable=False),
        sa.Column("char_start", sa.Integer(), nullable=True),
        sa.Column("char_end", sa.Integer(), nullable=True),
        sa.Column("milvus_id", sa.String(64), nullable=True),
        sa.Column("embedding_status", sa.Enum("pending", "success", "failed"), nullable=False, server_default="pending"),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_document_id", "chunks", ["document_id"])
    op.create_index("idx_milvus_id", "chunks", ["milvus_id"])
    op.create_index("idx_item_name", "chunks", ["item_name"])

    op.create_table(
        "questions",
        sa.Column("id", sa.BigInteger(), autoincrement=True, nullable=False),
        sa.Column("document_id", sa.BigInteger(), sa.ForeignKey("documents.id", ondelete="CASCADE"), nullable=False),
        sa.Column("question_code", sa.String(128), nullable=False),
        sa.Column("question_type", sa.Enum("single_choice", "multiple_choice", "true_false", "fill_blank", "short_answer"), nullable=False),
        sa.Column("content", sa.Text(), nullable=False),
        sa.Column("options", sa.JSON(), nullable=True),
        sa.Column("answer", sa.Text(), nullable=True),
        sa.Column("explanation", sa.Text(), nullable=True),
        sa.Column("course_id", sa.BigInteger(), nullable=True),
        sa.Column("question_bank_name", sa.String(255), nullable=True),
        sa.Column("difficulty", sa.Integer(), nullable=True),
        sa.Column("knowledge_points", sa.JSON(), nullable=True),
        sa.Column("milvus_id", sa.String(64), nullable=True),
        sa.Column("created_at", sa.DateTime(), server_default=sa.func.now()),
        sa.Column("updated_at", sa.DateTime(), server_default=sa.func.now(), onupdate=sa.func.now()),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("idx_question_code", "questions", ["question_code"])
    op.create_index("idx_question_type", "questions", ["question_type"])
    op.create_index("idx_question_bank", "questions", ["question_bank_name"])


def downgrade() -> None:
    op.drop_table("questions")
    op.drop_table("chunks")
    op.drop_table("documents")
    op.drop_table("ingestion_tasks")
