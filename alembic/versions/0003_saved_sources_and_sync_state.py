"""Saved source provenance and incremental sync cursor

Revision ID: 0003
Revises: 0002
"""
from alembic import op
import sqlalchemy as sa

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "saved_sources",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("post_id", sa.Integer(), sa.ForeignKey("posts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("from_instagram", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("from_dtiv", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("post_id"),
    )
    op.create_index("ix_saved_sources_post_id", "saved_sources", ["post_id"])

    # Existing Saved rows came from the Instagram sync feature in dev.9/dev.10.
    op.execute(
        "INSERT INTO saved_sources (post_id, from_instagram, from_dtiv, updated_at) "
        "SELECT post_id, 1, 0, CURRENT_TIMESTAMP FROM saved_items"
    )

    op.create_table(
        "saved_sync_state",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("next_cursor", sa.Text(), nullable=True),
        sa.Column("reached_end", sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
    )


def downgrade():
    op.drop_table("saved_sync_state")
    op.drop_index("ix_saved_sources_post_id", table_name="saved_sources")
    op.drop_table("saved_sources")
