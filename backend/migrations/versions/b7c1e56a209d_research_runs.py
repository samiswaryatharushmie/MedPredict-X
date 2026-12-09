"""Add synthetic research run history."""
from alembic import op
import sqlalchemy as sa
revision = 'b7c1e56a209d'
down_revision = '9a4e61b23c10'
branch_labels = None
depends_on = None

def upgrade():
    op.create_table('research_runs',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('user_id', sa.Integer(), sa.ForeignKey('users.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('mode', sa.String(16), nullable=False),
        sa.Column('artifact_sha256', sa.String(64), nullable=False),
        sa.Column('features', sa.JSON(), nullable=False),
        sa.Column('result', sa.JSON(), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False))
    op.create_index('ix_research_runs_user_id', 'research_runs', ['user_id'])

def downgrade():
    op.drop_index('ix_research_runs_user_id', table_name='research_runs')
    op.drop_table('research_runs')
