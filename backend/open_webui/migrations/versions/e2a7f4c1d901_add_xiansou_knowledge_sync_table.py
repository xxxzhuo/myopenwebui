"""add xiansou knowledge sync table

Revision ID: e2a7f4c1d901
Revises: f1e2d3c4b5a6
Create Date: 2026-04-08 14:20:00.000000

"""

from alembic import op
import sqlalchemy as sa


revision = "e2a7f4c1d901"
down_revision = "f1e2d3c4b5a6"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "xiansou_knowledge_sync",
        sa.Column("id", sa.String(), nullable=False),
        sa.Column("knowledge_id", sa.String(), nullable=False),
        sa.Column("file_id", sa.String(), nullable=False),
        sa.Column("user_id", sa.String(), nullable=False),
        sa.Column("document_id", sa.String(), nullable=True),
        sa.Column("task_id", sa.String(), nullable=True),
        sa.Column("status", sa.String(), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("created_at", sa.BigInteger(), nullable=False),
        sa.Column("updated_at", sa.BigInteger(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_xiansou_knowledge_sync_knowledge_id",
        "xiansou_knowledge_sync",
        ["knowledge_id"],
        unique=False,
    )
    op.create_index(
        "ix_xiansou_knowledge_sync_file_id",
        "xiansou_knowledge_sync",
        ["file_id"],
        unique=False,
    )


def downgrade():
    op.drop_index("ix_xiansou_knowledge_sync_file_id", table_name="xiansou_knowledge_sync")
    op.drop_index(
        "ix_xiansou_knowledge_sync_knowledge_id", table_name="xiansou_knowledge_sync"
    )
    op.drop_table("xiansou_knowledge_sync")
