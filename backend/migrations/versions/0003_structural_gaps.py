"""classify structural and unexpected market-data gaps

Revision ID: 0003_structural_gaps
Revises: 0002_market_data
Create Date: 2026-09-04
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision = "0003_structural_gaps"
down_revision = "0002_market_data"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column(
        "market_data_coverage",
        sa.Column("structural_gap_count", sa.BigInteger(), server_default="0", nullable=False),
    )
    op.add_column(
        "market_data_coverage",
        sa.Column("unexpected_gap_count", sa.BigInteger(), server_default="0", nullable=False),
    )


def downgrade() -> None:
    op.drop_column("market_data_coverage", "unexpected_gap_count")
    op.drop_column("market_data_coverage", "structural_gap_count")
