"""invoice status, numbering, detail level; link time entries to invoices

Revision ID: c4e1a9d2f7b3
Revises: 3a52779db100
Create Date: 2026-12-14

"""
from alembic import op
import sqlalchemy as sa

revision = 'c4e1a9d2f7b3'
down_revision = '3a52779db100'
branch_labels = None
depends_on = None


def upgrade():
    # time_entries -> invoices (NULL = unbilled)
    op.add_column('time_entries', sa.Column('invoice_id', sa.Integer(), nullable=True))
    op.create_foreign_key('time_entries_invoice_id_fkey', 'time_entries', 'invoices', ['invoice_id'], ['id'])
    op.create_index('ix_time_entries_invoice_id', 'time_entries', ['invoice_id'])

    # invoices: replace `paid` boolean with a status
    op.add_column('invoices', sa.Column('number', sa.String(length=20), nullable=True))
    op.create_unique_constraint('invoices_number_key', 'invoices', ['number'])
    op.add_column('invoices', sa.Column('status', sa.String(length=10), nullable=False, server_default='draft'))
    op.add_column('invoices', sa.Column('detail_level', sa.String(length=10), nullable=False, server_default='summary'))
    op.add_column('invoices', sa.Column('issued_at', sa.DateTime(), nullable=True))
    op.add_column('invoices', sa.Column('due_date', sa.Date(), nullable=True))
    op.execute("UPDATE invoices SET status = 'paid' WHERE paid IS TRUE")
    op.drop_column('invoices', 'paid')

    op.add_column('invoice_line_items', sa.Column('description', sa.String(length=255), nullable=True))

    # money as exact decimals
    op.alter_column('clients', 'current_rate', type_=sa.Numeric(8, 2),
                    existing_nullable=False, postgresql_using='current_rate::numeric(8,2)')


def downgrade():
    op.alter_column('clients', 'current_rate', type_=sa.Float(), existing_nullable=False)
    op.drop_column('invoice_line_items', 'description')

    op.add_column('invoices', sa.Column('paid', sa.Boolean(), nullable=True))
    op.execute("UPDATE invoices SET paid = (status = 'paid')")
    op.drop_column('invoices', 'due_date')
    op.drop_column('invoices', 'issued_at')
    op.drop_column('invoices', 'detail_level')
    op.drop_column('invoices', 'status')
    op.drop_constraint('invoices_number_key', 'invoices', type_='unique')
    op.drop_column('invoices', 'number')

    op.drop_index('ix_time_entries_invoice_id', table_name='time_entries')
    op.drop_constraint('time_entries_invoice_id_fkey', 'time_entries', type_='foreignkey')
    op.drop_column('time_entries', 'invoice_id')
