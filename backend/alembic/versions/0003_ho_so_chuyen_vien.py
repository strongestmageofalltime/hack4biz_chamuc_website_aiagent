"""Thông tin chuyên viên hiển thị cho khách hàng: chức danh, đơn vị, giới thiệu

Revision ID: 0003
Revises: 0002
"""
import sqlalchemy as sa
from alembic import op


revision = '0003'
down_revision = '0002'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Chỉ thêm cột, không dựng lại bảng users (xem DECISION_LOG về migration 0002)
    op.add_column('users', sa.Column('job_title', sa.String(length=120), nullable=True))
    op.add_column('users', sa.Column('unit', sa.String(length=160), nullable=True))
    op.add_column('users', sa.Column('bio', sa.String(length=600), nullable=True))


def downgrade() -> None:
    with op.batch_alter_table('users') as b:
        b.drop_column('bio')
        b.drop_column('unit')
        b.drop_column('job_title')
