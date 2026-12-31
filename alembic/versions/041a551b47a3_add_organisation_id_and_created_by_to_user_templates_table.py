"""Add organisation id as a foreign key to user_templates table, add created_by column.
Also adds a check constraint that a template has exactly one owner by checking it has either an organisation_id or
a user_id.

Revision ID: 041a551b47a3
Revises: 411a5105c9b5
Create Date: 2026-12-15 17:13:28.121656

"""

from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = "041a551b47a3"
down_revision: Union[str, None] = "411a5105c9b5"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

TEMPLATE_ORGANISATION_FOREIGN_KEY = "fk_template_organisation_id"
TEMPLATE_USER_FOREIGN_KEY = "fk_template_user_id_created_by"


def upgrade() -> None:
    op.add_column("user_template", sa.Column("organisation_id", sa.Uuid(), nullable=True))
    op.create_foreign_key(
        TEMPLATE_ORGANISATION_FOREIGN_KEY, "user_template", "organisation", ["organisation_id"], ["id"]
    )

    op.add_column("user_template", sa.Column("created_by", sa.Uuid(), nullable=True))
    op.create_foreign_key(TEMPLATE_USER_FOREIGN_KEY, "user_template", "user", ["created_by"], ["id"])

    op.create_check_constraint(
        "ck_user_template_exactly_one_owner",
        "user_template",
        "num_nonnulls(user_id, organisation_id) = 1",
    )


def downgrade() -> None:
    op.drop_constraint("ck_user_template_exactly_one_owner", "user_template", type_="check")
    op.drop_column("user_template", "organisation_id")
    op.drop_column("user_template", "created_by")
