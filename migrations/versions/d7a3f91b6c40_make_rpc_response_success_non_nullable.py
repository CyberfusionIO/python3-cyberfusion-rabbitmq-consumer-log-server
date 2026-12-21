"""Make success on RPC response logs non-nullable

Revision ID: d7a3f91b6c40
Revises: b41e7c0a5d92
Create Date: 2026-12-21 10:02:00.000000

"""

import sqlalchemy as sa
from alembic import op


# revision identifiers, used by Alembic.
revision = "d7a3f91b6c40"
down_revision = "b41e7c0a5d92"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.alter_column(
        "rpc_responses_logs", "success", existing_type=sa.Boolean(), nullable=False
    )


def downgrade() -> None:
    op.alter_column(
        "rpc_responses_logs", "success", existing_type=sa.Boolean(), nullable=True
    )
