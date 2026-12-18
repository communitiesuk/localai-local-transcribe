"""Add organisation id as a foreign key to user_templates table

Revision ID: 041a551b47a3
Revises: 411a5105c9b5
Create Date: 2026-12-15 17:13:28.121656

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '041a551b47a3'
down_revision: Union[str, None] = '411a5105c9b5'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None

TEMPLATE_ORGANISATION_FOREIGN_KEY = "fk_template_organisation_id"


def upgrade() -> None:
    # Add organisation_id as foreign key to user_template table
    op.add_column('user_template', sa.Column('organisation_id', sa.Uuid(), nullable=True))
    op.create_foreign_key(TEMPLATE_ORGANISATION_FOREIGN_KEY, 'user_template', 'organisation', ['organisation_id'], ['id'])


def downgrade() -> None:
    op.drop_constraint(TEMPLATE_ORGANISATION_FOREIGN_KEY, 'user_template', type_='foreignkey')
    op.drop_column('user_template', 'organisation_id')
