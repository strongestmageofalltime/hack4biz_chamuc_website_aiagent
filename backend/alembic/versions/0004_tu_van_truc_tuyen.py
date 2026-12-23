"""Tư vấn trực tuyến AI–RM: trạng thái hội thoại, yêu cầu chuyển chuyên viên, tệp đính kèm, ghi chú nội bộ

Revision ID: 0004
Revises: 0003
"""
import sqlalchemy as sa
from alembic import op


revision = '0004'
down_revision = '0003'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Chỉ thêm cột vào bảng messages, không dựng lại bảng (xem DECISION_LOG về migration 0002)
    op.add_column('messages', sa.Column('kind', sa.String(length=16), nullable=False, server_default='USER'))
    op.add_column('messages', sa.Column('internal', sa.Boolean(), nullable=False, server_default=sa.false()))
    op.add_column('messages', sa.Column('needs_staff', sa.Boolean(), nullable=False, server_default=sa.true()))
    op.add_column('messages', sa.Column('meta', sa.JSON(), nullable=True))
    op.add_column('messages', sa.Column('attachment_id', sa.Integer(), nullable=True))
    op.create_table(
        'conversations',
        sa.Column('sme_id', sa.String(length=32), sa.ForeignKey('smes.id'), primary_key=True),
        sa.Column('state', sa.String(length=16), nullable=False),
        sa.Column('assignee_id', sa.Integer(), sa.ForeignKey('users.id'), nullable=True),
        sa.Column('request_id', sa.Integer(), nullable=True),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
    )
    op.create_table(
        'support_requests',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('sme_id', sa.String(length=32), sa.ForeignKey('smes.id'), nullable=False, index=True),
        sa.Column('reason', sa.String(length=16), nullable=False),
        sa.Column('category', sa.String(length=16), nullable=False),
        sa.Column('priority', sa.String(length=8), nullable=False),
        sa.Column('status', sa.String(length=16), nullable=False, index=True),
        sa.Column('summary', sa.JSON(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False, index=True),
        sa.Column('accepted_by', sa.Integer(), sa.ForeignKey('users.id'), nullable=True),
        sa.Column('accepted_at', sa.DateTime(), nullable=True),
        sa.Column('first_reply_at', sa.DateTime(), nullable=True),
        sa.Column('resolved_by', sa.Integer(), sa.ForeignKey('users.id'), nullable=True),
        sa.Column('resolved_at', sa.DateTime(), nullable=True),
        sa.Column('resolution', sa.Text(), nullable=False, server_default=''),
        sa.Column('reopened', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('rating', sa.Integer(), nullable=True),
        sa.Column('rating_note', sa.Text(), nullable=False, server_default=''),
    )
    op.create_table(
        'message_attachments',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('sme_id', sa.String(length=32), sa.ForeignKey('smes.id'), nullable=False, index=True),
        sa.Column('uploaded_by', sa.Integer(), sa.ForeignKey('users.id'), nullable=False),
        sa.Column('filename', sa.String(length=255), nullable=False),
        sa.Column('content_type', sa.String(length=100), nullable=False),
        sa.Column('size', sa.Integer(), nullable=False),
        sa.Column('sha256', sa.String(length=64), nullable=False),
        sa.Column('content', sa.LargeBinary(), nullable=False),
        sa.Column('created_at', sa.DateTime(), nullable=False),
    )


def downgrade() -> None:
    op.drop_table('message_attachments')
    op.drop_table('support_requests')
    op.drop_table('conversations')
    with op.batch_alter_table('messages') as b:
        for c in ('attachment_id', 'meta', 'needs_staff', 'internal', 'kind'):
            b.drop_column(c)
