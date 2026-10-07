"""Saved index and Instagram Collection membership

Revision ID: 0002
Revises: 0001
"""
from alembic import op
import sqlalchemy as sa

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "saved_items",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("post_id", sa.Integer(), sa.ForeignKey("posts.id", ondelete="CASCADE"), nullable=False),
        sa.Column("preview_url", sa.Text(), nullable=True),
        sa.Column("remote_media_type", sa.String(32), nullable=False),
        sa.Column("remote_media_count", sa.Integer(), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("first_seen_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=False),
        sa.UniqueConstraint("post_id"),
    )
    op.create_index("ix_saved_items_post_id", "saved_items", ["post_id"])
    op.create_index("ix_saved_items_status", "saved_items", ["status"])

    op.create_table(
        "post_instagram_collection",
        sa.Column("post_id", sa.Integer(), sa.ForeignKey("posts.id", ondelete="CASCADE"), primary_key=True),
        sa.Column(
            "collection_id",
            sa.Integer(),
            sa.ForeignKey("instagram_collections.id", ondelete="CASCADE"),
            primary_key=True,
        ),
    )


def downgrade():
    op.drop_table("post_instagram_collection")
    op.drop_index("ix_saved_items_status", table_name="saved_items")
    op.drop_index("ix_saved_items_post_id", table_name="saved_items")
    op.drop_table("saved_items")
