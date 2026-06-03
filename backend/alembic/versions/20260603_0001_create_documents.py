"""create documents

Revision ID: 20260603_0001
Revises:
Create Date: 2026-06-03
"""

from collections.abc import Sequence

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision: str = "20260603_0001"
down_revision: str | None = None
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "documents",
        sa.Column("id", sa.String(length=64), nullable=False),
        sa.Column("tenant_id", sa.String(length=128), nullable=False),
        sa.Column("title", sa.String(length=500), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
        sa.Column("metadata", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index("ix_documents_tenant_document", "documents", ["tenant_id", "id"], unique=True)
    op.create_index("ix_documents_tenant_id", "documents", ["tenant_id"])
    op.execute(
        """
        CREATE INDEX ix_documents_tenant_search
        ON documents
        USING GIN (
            to_tsvector(
                'english',
                coalesce(title, '') || ' ' || coalesce(body, '')
            )
        )
        """
    )


def downgrade() -> None:
    op.drop_index("ix_documents_tenant_search", table_name="documents")
    op.drop_index("ix_documents_tenant_id", table_name="documents")
    op.drop_index("ix_documents_tenant_document", table_name="documents")
    op.drop_table("documents")
