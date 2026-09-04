"""bootstrap baseline

Revision ID: 0001_bootstrap
Revises:
Create Date: 2026-09-04
"""

revision = "0001_bootstrap"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    """P1 intentionally creates no domain table."""


def downgrade() -> None:
    """Nothing to remove in the P1 baseline."""
