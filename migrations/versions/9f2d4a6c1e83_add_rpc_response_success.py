"""Add success to RPC response logs

Revision ID: 9f2d4a6c1e83
Revises: 3c8e1f4b9d27
Create Date: 2026-12-21 10:00:00.000000

"""

import sqlalchemy as sa
from alembic import op


# revision identifiers, used by Alembic.
revision = "9f2d4a6c1e83"
down_revision = "3c8e1f4b9d27"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "rpc_responses_logs",
        sa.Column("success", sa.Boolean(), nullable=False, server_default=sa.false()),
    )

    # Payloads without boolean 'success' stay false, matching the API
    op.execute(
        "UPDATE rpc_responses_logs SET success = IFNULL("
        "JSON_TYPE(JSON_EXTRACT(response_payload, '$.success')) = 'BOOLEAN' "
        "AND JSON_EXTRACT(response_payload, '$.success') = true, 0)"
    )

    op.alter_column(
        "rpc_responses_logs",
        "success",
        existing_type=sa.Boolean(),
        existing_nullable=False,
        server_default=None,
    )


def downgrade() -> None:
    op.drop_column("rpc_responses_logs", "success")
