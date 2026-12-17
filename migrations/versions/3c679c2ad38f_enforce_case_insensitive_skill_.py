"""Enforce case insensitive skill uniqueness"""

from alembic import op
import sqlalchemy as sa

revision = "3c679c2ad38f"
down_revision = "b2f3e4bbecaf"
branch_labels = None
depends_on = None


def upgrade():
    op.create_index("uq_skills_name_lower", "skills", [sa.literal_column("lower(name)")], unique=True)


def downgrade():
    op.drop_index("uq_skills_name_lower", table_name="skills")
