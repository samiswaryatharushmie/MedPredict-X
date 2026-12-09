"""Allow independent researcher accounts; preserve PostgreSQL records."""
from alembic import op, context
import sqlalchemy as sa
revision = 'c82d10f6a341'
down_revision = 'b7c1e56a209d'
branch_labels = None
depends_on = None
OLD = "(role = 'admin' AND patient_id IS NULL) OR (role = 'patient' AND patient_id IS NOT NULL)"
NEW = "(role IN ('admin', 'researcher') AND patient_id IS NULL) OR (role = 'patient' AND patient_id IS NOT NULL)"

def replace_constraint(rule):
    if op.get_context().dialect.name == 'sqlite':
        # Only for disposable empty-account SQLite integration databases. Rebuilding
        # a referenced users table with foreign keys enabled is unsafe with live data.
        if context.is_offline_mode() or op.get_bind().execute(sa.text('SELECT COUNT(*) FROM users')).scalar():
            raise RuntimeError('SQLite migration requires an empty users table; use PostgreSQL for persisted accounts.')
        with op.batch_alter_table('users') as batch:
            batch.drop_constraint('ck_users_role_patient', type_='check')
            batch.create_check_constraint('ck_users_role_patient', rule)
    else:
        op.drop_constraint('ck_users_role_patient', 'users', type_='check')
        op.create_check_constraint('ck_users_role_patient', 'users', rule)

def upgrade():
    replace_constraint(NEW)

def downgrade():
    if context.is_offline_mode():
        raise RuntimeError('Downgrade requires an online check for researcher accounts.')
    if op.get_bind().execute(sa.text("SELECT COUNT(*) FROM users WHERE role = 'researcher'")).scalar():
        raise RuntimeError('Researcher accounts exist; downgrade blocked to preserve their history.')
    replace_constraint(OLD)
