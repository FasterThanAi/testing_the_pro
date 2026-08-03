"""baseline

Revision ID: 2f8360d65653
Revises:
Create Date: 2026-08-03

Empty baseline. Phase 1 adds Organization/User/AuditLog on top of this.
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "2f8360d65653"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    pass


def downgrade() -> None:
    pass
