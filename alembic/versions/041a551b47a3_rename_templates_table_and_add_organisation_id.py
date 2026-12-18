"""Rename templates table and add organisation id as a foreign key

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
    # Rename table and references
    op.rename_table('user_template','template')
    op.alter_column('template_question', 'user_template_id', new_column_name='template_id')
    op.alter_column('minute', 'user_template_id', new_column_name='template_id')

    # Add organisation_id as foreign key to templates table
    op.add_column('template', sa.Column('organisation_id', sa.Uuid(), nullable=True))
    op.create_foreign_key(TEMPLATE_ORGANISATION_FOREIGN_KEY, 'template', 'organisation', ['organisation_id'], ['id'])


def downgrade() -> None:
    op.rename_table('template','user_template')
    op.alter_column('template_question', 'template_id', new_column_name='user_template_id')
    op.alter_column('minute', 'template_id', new_column_name='user_template_id')

    op.drop_constraint(TEMPLATE_ORGANISATION_FOREIGN_KEY, 'template', type_='foreignkey')
    op.drop_column('template', 'organisation_id')
