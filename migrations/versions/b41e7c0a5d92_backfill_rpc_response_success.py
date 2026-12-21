"""Backfill success on RPC response logs

Revision ID: b41e7c0a5d92
Revises: 9f2d4a6c1e83
Create Date: 2026-12-21 10:01:00.000000

"""

import json
from typing import Optional

from alembic import op
from sqlalchemy import Boolean, Integer, select
from sqlalchemy.dialects.mysql import LONGTEXT
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column


# revision identifiers, used by Alembic.
revision = "b41e7c0a5d92"
down_revision = "9f2d4a6c1e83"
branch_labels = None
depends_on = None

BATCH_SIZE = 1000


# Frozen copy of the model, so later model changes don't break this migration


class Base(DeclarativeBase):
    pass


class RPCResponseLog(Base):
    __tablename__ = "rpc_responses_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    response_payload: Mapped[str] = mapped_column(LONGTEXT)
    success: Mapped[Optional[bool]] = mapped_column(Boolean)


def upgrade() -> None:
    session = Session(bind=op.get_bind())

    last_id = 0

    while True:
        rpc_response_logs = session.scalars(
            select(RPCResponseLog)
            .where(RPCResponseLog.id > last_id)
            .order_by(RPCResponseLog.id)
            .limit(BATCH_SIZE)
        ).all()

        if not rpc_response_logs:
            break

        for rpc_response_log in rpc_response_logs:
            # Same rule as the API: anything but boolean true is false
            rpc_response_log.success = (
                json.loads(rpc_response_log.response_payload).get("success") is True
            )

        session.flush()
        session.expunge_all()

        last_id = rpc_response_logs[-1].id


def downgrade() -> None:
    pass
