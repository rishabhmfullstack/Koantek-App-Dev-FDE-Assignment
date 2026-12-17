"""Initial normalized matchmaker schema"""

from alembic import op
import sqlalchemy as sa

revision = "b2f3e4bbecaf"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    op.create_table(
        "consultants",
        sa.Column("full_name", sa.String(length=120), nullable=False),
        sa.Column("email", sa.String(length=254), nullable=False),
        sa.Column("job_title", sa.String(length=120), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("years_experience", sa.Integer(), nullable=False),
        sa.Column("timezone", sa.String(length=80), nullable=False),
        sa.Column("available", sa.Boolean(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("years_experience >= 0 AND years_experience <= 70"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("email"),
    )
    op.create_index(op.f("ix_consultants_available"), "consultants", ["available"], unique=False)
    op.create_index(op.f("ix_consultants_full_name"), "consultants", ["full_name"], unique=False)
    op.create_index(op.f("ix_consultants_timezone"), "consultants", ["timezone"], unique=False)
    op.create_table(
        "skills",
        sa.Column("name", sa.String(length=80), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("name"),
    )
    op.create_table(
        "collaboration_requests",
        sa.Column("sender_id", sa.Uuid(), nullable=False),
        sa.Column("recipient_id", sa.Uuid(), nullable=False),
        sa.Column("title", sa.String(length=160), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("request_type", sa.String(length=40), nullable=False),
        sa.Column("priority", sa.String(length=10), nullable=False),
        sa.Column("preferred_date", sa.DateTime(timezone=True), nullable=True),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("priority IN ('Low','Normal','High')"),
        sa.CheckConstraint(
            "request_type IN ('Knowledge Sharing','Technical Review','Architecture Discussion','Troubleshooting Assistance')"
        ),
        sa.CheckConstraint("status IN ('Pending','Accepted','Completed','Declined','Cancelled')"),
        sa.CheckConstraint("sender_id != recipient_id"),
        sa.ForeignKeyConstraint(
            ["recipient_id"],
            ["consultants.id"],
        ),
        sa.ForeignKeyConstraint(
            ["sender_id"],
            ["consultants.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        op.f("ix_collaboration_requests_recipient_id"),
        "collaboration_requests",
        ["recipient_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_collaboration_requests_sender_id"), "collaboration_requests", ["sender_id"], unique=False
    )
    op.create_index(
        op.f("ix_collaboration_requests_status"), "collaboration_requests", ["status"], unique=False
    )
    op.create_table(
        "consultant_skills",
        sa.Column("consultant_id", sa.Uuid(), nullable=False),
        sa.Column("skill_id", sa.Uuid(), nullable=False),
        sa.Column("proficiency", sa.String(length=20), nullable=False),
        sa.CheckConstraint("proficiency IN ('Beginner','Intermediate','Advanced','Expert')"),
        sa.ForeignKeyConstraint(["consultant_id"], ["consultants.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["skill_id"],
            ["skills.id"],
        ),
        sa.PrimaryKeyConstraint("consultant_id", "skill_id"),
    )
    op.create_index(op.f("ix_consultant_skills_skill_id"), "consultant_skills", ["skill_id"], unique=False)
    op.create_table(
        "projects",
        sa.Column("owner_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(length=160), nullable=False),
        sa.Column("domain", sa.String(length=80), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("timezone", sa.String(length=80), nullable=False),
        sa.Column("assistance", sa.Text(), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.CheckConstraint("status IN ('Active','Completed','On Hold')"),
        sa.ForeignKeyConstraint(
            ["owner_id"],
            ["consultants.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_projects_domain"), "projects", ["domain"], unique=False)
    op.create_index(op.f("ix_projects_owner_id"), "projects", ["owner_id"], unique=False)
    op.create_index(op.f("ix_projects_status"), "projects", ["status"], unique=False)
    op.create_table(
        "project_members",
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("consultant_id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(["consultant_id"], ["consultants.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("project_id", "consultant_id"),
    )
    op.create_index(
        op.f("ix_project_members_consultant_id"), "project_members", ["consultant_id"], unique=False
    )
    op.create_table(
        "project_skills",
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("skill_id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["skill_id"],
            ["skills.id"],
        ),
        sa.PrimaryKeyConstraint("project_id", "skill_id"),
    )
    op.create_index(op.f("ix_project_skills_skill_id"), "project_skills", ["skill_id"], unique=False)
    op.create_table(
        "request_activity",
        sa.Column("request_id", sa.Uuid(), nullable=False),
        sa.Column("actor_id", sa.Uuid(), nullable=False),
        sa.Column("status", sa.String(length=20), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(
            ["actor_id"],
            ["consultants.id"],
        ),
        sa.ForeignKeyConstraint(["request_id"], ["collaboration_requests.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(op.f("ix_request_activity_actor_id"), "request_activity", ["actor_id"], unique=False)
    op.create_index(op.f("ix_request_activity_request_id"), "request_activity", ["request_id"], unique=False)
    op.create_table(
        "request_skills",
        sa.Column("request_id", sa.Uuid(), nullable=False),
        sa.Column("skill_id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(["request_id"], ["collaboration_requests.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(
            ["skill_id"],
            ["skills.id"],
        ),
        sa.PrimaryKeyConstraint("request_id", "skill_id"),
    )
    op.create_index(op.f("ix_request_skills_skill_id"), "request_skills", ["skill_id"], unique=False)


def downgrade():
    op.drop_index(op.f("ix_request_skills_skill_id"), table_name="request_skills")
    op.drop_table("request_skills")
    op.drop_index(op.f("ix_request_activity_request_id"), table_name="request_activity")
    op.drop_index(op.f("ix_request_activity_actor_id"), table_name="request_activity")
    op.drop_table("request_activity")
    op.drop_index(op.f("ix_project_skills_skill_id"), table_name="project_skills")
    op.drop_table("project_skills")
    op.drop_index(op.f("ix_project_members_consultant_id"), table_name="project_members")
    op.drop_table("project_members")
    op.drop_index(op.f("ix_projects_status"), table_name="projects")
    op.drop_index(op.f("ix_projects_owner_id"), table_name="projects")
    op.drop_index(op.f("ix_projects_domain"), table_name="projects")
    op.drop_table("projects")
    op.drop_index(op.f("ix_consultant_skills_skill_id"), table_name="consultant_skills")
    op.drop_table("consultant_skills")
    op.drop_index(op.f("ix_collaboration_requests_status"), table_name="collaboration_requests")
    op.drop_index(op.f("ix_collaboration_requests_sender_id"), table_name="collaboration_requests")
    op.drop_index(op.f("ix_collaboration_requests_recipient_id"), table_name="collaboration_requests")
    op.drop_table("collaboration_requests")
    op.drop_table("skills")
    op.drop_index(op.f("ix_consultants_timezone"), table_name="consultants")
    op.drop_index(op.f("ix_consultants_full_name"), table_name="consultants")
    op.drop_index(op.f("ix_consultants_available"), table_name="consultants")
    op.drop_table("consultants")
