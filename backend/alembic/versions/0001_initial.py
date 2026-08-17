"""Initial schema bootstrap.

This migration creates all tables from the current ORM metadata. Subsequent
schema changes should be captured with `alembic revision --autogenerate`.
"""
from alembic import op
import sqlalchemy as sa

from app import models  # noqa: F401
from app.db.base import Base

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    Base.metadata.create_all(bind=bind)


def downgrade() -> None:
    bind = op.get_bind()
    Base.metadata.drop_all(bind=bind)
