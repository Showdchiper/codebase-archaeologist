"""Record the exact Git commit used by an analysis snapshot."""

from alembic import op
import sqlalchemy as sa

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("repositories", sa.Column("commit_sha", sa.String(40), nullable=True))


def downgrade() -> None:
    op.drop_column("repositories", "commit_sha")
