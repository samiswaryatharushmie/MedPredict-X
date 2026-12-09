"""Tag historical glycemic runs and support new research domains."""
from alembic import op, context
import sqlalchemy as sa
revision = 'd14a7c9e210b'
down_revision = 'c82d10f6a341'
branch_labels = None
depends_on = None

def upgrade():
    op.add_column('research_runs', sa.Column('domain', sa.String(24), nullable=False, server_default='glycemic'))

def downgrade():
    if context.is_offline_mode() or op.get_bind().execute(sa.text("SELECT COUNT(*) FROM research_runs WHERE domain <> 'glycemic'")).scalar():
        raise RuntimeError('Downgrade blocked: preserve non-glycemic run identity.')
    op.drop_column('research_runs', 'domain')
