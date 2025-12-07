"""add figures and tables enums and fields

Revision ID: 002
Revises: 
Create Date: 2025-12-06

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers
revision = '002'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # 删除旧的枚举类型（如果存在）
    op.execute('DROP TYPE IF EXISTS figstatus CASCADE')
    op.execute('DROP TYPE IF EXISTS tablestatus CASCADE')
    
    # 创建新的枚举类型
    op.execute("CREATE TYPE figstatus AS ENUM ('uploaded', 'matched', 'ai_generate', 'generated')")
    op.execute("CREATE TYPE tablestatus AS ENUM ('pending', 'generated', 'manual')")
    
    # 修改 figures 表
    op.add_column('figures', sa.Column('fig_status', postgresql.ENUM('uploaded', 'matched', 'ai_generate', 'generated', name='figstatus', create_type=False), server_default=sa.text("'uploaded'::figstatus"), nullable=False))
    op.add_column('figures', sa.Column('description', sa.Text(), nullable=True))
    op.add_column('figures', sa.Column('position', sa.String(20), server_default='here', nullable=False))
    op.alter_column('figures', 'figure_type', nullable=True)
    
    # 创建 tables 表
    op.create_table('tables',
        sa.Column('id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('paper_id', postgresql.UUID(as_uuid=True), nullable=False),
        sa.Column('section_id', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('table_id', sa.String(50), nullable=False),
        sa.Column('caption', sa.String(500), nullable=False),
        sa.Column('table_status', postgresql.ENUM('pending', 'generated', 'manual', name='tablestatus', create_type=False), server_default=sa.text("'pending'::tablestatus"), nullable=False),
        sa.Column('content', sa.Text(), nullable=True),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('file_path', sa.String(500), nullable=True),
        sa.Column('created_at', sa.DateTime(), nullable=False),
        sa.Column('updated_at', sa.DateTime(), nullable=False),
        sa.ForeignKeyConstraint(['paper_id'], ['papers.id'], ondelete='CASCADE'),
        sa.ForeignKeyConstraint(['section_id'], ['sections.id'], ondelete='SET NULL'),
        sa.PrimaryKeyConstraint('id')
    )


def downgrade() -> None:
    op.drop_table('tables')
    op.drop_column('figures', 'position')
    op.drop_column('figures', 'description')
    op.drop_column('figures', 'fig_status')
    op.alter_column('figures', 'figure_type', nullable=False)
    
    op.execute('DROP TYPE IF EXISTS figstatus')
    op.execute('DROP TYPE IF EXISTS tablestatus')
