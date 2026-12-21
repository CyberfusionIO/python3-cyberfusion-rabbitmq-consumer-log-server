"""Add index for RPC response success filter

Revision ID: e5b8c2d94f17
Revises: d7a3f91b6c40
Create Date: 2026-12-21 11:00:00.000000

"""

from alembic import op


# revision identifiers, used by Alembic.
revision = "e5b8c2d94f17"
down_revision = "d7a3f91b6c40"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_index(
        "ix_rpc_responses_logs_success_correlation_id",
        "rpc_responses_logs",
        ["success", "correlation_id"],
    )


def downgrade() -> None:
    op.drop_index(
        "ix_rpc_responses_logs_success_correlation_id",
        table_name="rpc_responses_logs",
    )
