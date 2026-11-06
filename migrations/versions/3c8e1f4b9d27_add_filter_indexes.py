"""Add indexes for RPC request filters

Revision ID: 3c8e1f4b9d27
Revises: 7a5a16c86789
Create Date: 2026-11-06 10:00:00.000000

"""

from alembic import op


# revision identifiers, used by Alembic.
revision = "3c8e1f4b9d27"
down_revision = "7a5a16c86789"
branch_labels = None
depends_on = None

COLUMNS = ["virtual_host_name", "exchange_name", "queue_name"]


def upgrade() -> None:
    for column in COLUMNS:
        op.create_index(
            f"ix_rpc_requests_logs_{column}_created_at",
            "rpc_requests_logs",
            [column, "created_at"],
        )


def downgrade() -> None:
    for column in COLUMNS:
        op.drop_index(
            f"ix_rpc_requests_logs_{column}_created_at",
            table_name="rpc_requests_logs",
        )
