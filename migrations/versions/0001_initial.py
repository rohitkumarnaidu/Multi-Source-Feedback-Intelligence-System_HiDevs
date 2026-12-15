"""Initial schema: feedback, sentiment_result, issue, feedback_issue, ingestion_run.

Revision ID: 0001_initial
Revises:
"""
from alembic import op
import sqlalchemy as sa

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "feedback",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("source", sa.String(32), nullable=False),
        sa.Column("external_id", sa.String(128), nullable=False),
        sa.Column("app_id", sa.String(128), nullable=True),
        sa.Column("author", sa.String(128), nullable=True),
        sa.Column("rating", sa.Float(), nullable=True),
        sa.Column("title", sa.String(512), nullable=True),
        sa.Column("text", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("language", sa.String(16), nullable=True),
        sa.Column("url", sa.String(1024), nullable=True),
        sa.Column("raw_json", sa.Text(), nullable=True),
        sa.Column("ingested_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("source", "external_id", "app_id", name="uq_feedback_source_ext_app"),
    )
    op.create_index("ix_feedback_source", "feedback", ["source"])
    op.create_index("ix_feedback_external_id", "feedback", ["external_id"])
    op.create_index("ix_feedback_app_id", "feedback", ["app_id"])
    op.create_index("ix_feedback_created_at", "feedback", ["created_at"])
    op.create_table(
        "sentiment_result",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("feedback_id", sa.Integer(), sa.ForeignKey("feedback.id", ondelete="CASCADE"), unique=True, nullable=False),
        sa.Column("label", sa.String(16), nullable=False),
        sa.Column("score", sa.Float(), nullable=False),
        sa.Column("confidence", sa.Float(), nullable=False),
        sa.Column("model", sa.String(64), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_sentiment_result_feedback_id", "sentiment_result", ["feedback_id"])
    op.create_index("ix_sentiment_result_label", "sentiment_result", ["label"])
    op.create_table(
        "issue",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("name", sa.String(128), nullable=False, unique=True),
        sa.Column("category", sa.String(32), nullable=True),
        sa.Column("keywords", sa.Text(), nullable=True),
        sa.Column("first_seen", sa.DateTime(timezone=True), nullable=True),
        sa.Column("last_seen", sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index("ix_issue_name", "issue", ["name"])
    op.create_table(
        "feedback_issue",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("feedback_id", sa.Integer(), sa.ForeignKey("feedback.id", ondelete="CASCADE"), nullable=False),
        sa.Column("issue_id", sa.Integer(), sa.ForeignKey("issue.id", ondelete="CASCADE"), nullable=False),
        sa.Column("relevance_score", sa.Float(), nullable=True),
        sa.UniqueConstraint("feedback_id", "issue_id", name="uq_feedback_issue"),
    )
    op.create_index("ix_feedback_issue_feedback_id", "feedback_issue", ["feedback_id"])
    op.create_index("ix_feedback_issue_issue_id", "feedback_issue", ["issue_id"])
    op.create_table(
        "ingestion_run",
        sa.Column("id", sa.Integer(), primary_key=True),
        sa.Column("source", sa.String(32), nullable=False),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("finished_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("fetched", sa.Integer(), nullable=True),
        sa.Column("inserted", sa.Integer(), nullable=True),
        sa.Column("skipped", sa.Integer(), nullable=True),
        sa.Column("errors", sa.Integer(), nullable=True),
        sa.Column("status", sa.String(32), nullable=True),
        sa.Column("message", sa.Text(), nullable=True),
    )
    op.create_index("ix_ingestion_run_source", "ingestion_run", ["source"])


def downgrade() -> None:
    op.drop_table("ingestion_run")
    op.drop_table("feedback_issue")
    op.drop_table("issue")
    op.drop_table("sentiment_result")
    op.drop_table("feedback")
