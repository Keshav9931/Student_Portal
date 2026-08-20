"""add questionnaire tables

Revision ID: c3d8e1f4a7b2
Revises: b7d4f1a9c2e6
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

revision = 'c3d8e1f4a7b2'
down_revision = 'b7d4f1a9c2e6'
branch_labels = None
depends_on = None


def upgrade():
    op.create_table('questionnaire_meta',
        sa.Column('id', sa.Integer(), primary_key=True),
        sa.Column('active_version', sa.Integer(), nullable=False, server_default='1'))
    op.execute("INSERT INTO questionnaire_meta (id, active_version) VALUES (1, 1)")
    op.create_table('questionnaire_questions',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('questionnaire_version', sa.Integer(), nullable=False),
        sa.Column('display_order', sa.Integer(), nullable=False),
        sa.Column('purpose', sa.String(30), nullable=False),
        sa.Column('question_type', sa.String(30), nullable=False),
        sa.Column('prompt_text', sa.String(500), nullable=False),
        sa.Column('help_text', sa.String(500)),
        sa.Column('is_required', sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.true()),
        sa.Column('maps_to_profile_field', sa.String(120)),
        sa.Column('config', postgresql.JSONB(), nullable=False, server_default='{}'),
        sa.Column('depends_on_question_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('questionnaire_questions.id')),
        sa.Column('depends_on_answer_value', sa.String(200)),
        sa.Column('created_at', sa.DateTime(timezone=True)),
        sa.Column('updated_at', sa.DateTime(timezone=True)))
    op.create_table('questionnaire_options',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('question_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('questionnaire_questions.id', ondelete='CASCADE'), nullable=False),
        sa.Column('option_value', sa.String(120), nullable=False),
        sa.Column('option_label', sa.String(200), nullable=False),
        sa.Column('display_order', sa.Integer(), nullable=False, server_default='0'),
        sa.Column('is_active', sa.Boolean(), nullable=False, server_default=sa.true()))
    op.create_table('user_questionnaire_responses',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False),
        sa.Column('question_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('questionnaire_questions.id'), nullable=False),
        sa.Column('questionnaire_version', sa.Integer(), nullable=False),
        sa.Column('answer_value', postgresql.JSONB(), nullable=False),
        sa.Column('answer_text_other', sa.Text()),
        sa.Column('answered_at', sa.DateTime(timezone=True)))
    op.create_index('ix_user_questionnaire_responses_user_id', 'user_questionnaire_responses', ['user_id'])
    op.create_table('user_questionnaire_status',
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE'), primary_key=True),
        sa.Column('questionnaire_version', sa.Integer(), nullable=False),
        sa.Column('current_question_order', sa.Integer(), nullable=False, server_default='1'),
        sa.Column('is_complete', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column('started_at', sa.DateTime(timezone=True)),
        sa.Column('completed_at', sa.DateTime(timezone=True)))
    op.create_table('student_profiles',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('user_id', postgresql.UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, unique=True),
        sa.Column('display_name', sa.String(100)),
        sa.Column('preferences', postgresql.JSONB(), nullable=False, server_default='{}'),
        sa.Column('updated_at', sa.DateTime(timezone=True)))
    op.create_index('ix_student_profiles_user_id', 'student_profiles', ['user_id'])
    q = [
        ('11111111-1111-4111-8111-111111111111', 1, 'account_role', 'choice', 'What best describes you?', 'Choose the option that fits you best.', 'account_role'),
        ('22222222-2222-4222-8222-222222222222', 2, 'interests', 'multi_choice', 'What are you interested in?', 'Select all that apply.', 'interests'),
        ('33333333-3333-4333-8333-333333333333', 3, 'study_year', 'choice', 'What is your current year of study?', None, 'study_year'),
        ('44444444-4444-4444-8444-444444444444', 4, 'budget', 'range', 'What monthly budget would you consider?', None, 'budget'),
        ('55555555-5555-4555-8555-555555555555', 5, 'learning_mode', 'choice', 'Which learning mode do you prefer?', None, 'learning_mode'),
        ('66666666-6666-4666-8666-666666666666', 6, 'rating', 'rating', 'How useful do you expect personalized recommendations to be?', None, 'recommendation_rating'),
    ]
    for ident, order, purpose, typ, prompt, help_text, field in q:
        config = '{"min":0,"max":10000,"step":500}' if typ == 'range' else ('{"min":1,"max":5}' if typ == 'rating' else '{}')
        op.execute(
            sa.text(
                "INSERT INTO questionnaire_questions "
                "(id,questionnaire_version,display_order,purpose,question_type,prompt_text,help_text,"
                "is_required,is_active,maps_to_profile_field,config) "
                "VALUES (CAST(:id AS uuid),1,:ord,:purpose,:typ,:prompt,:help_text,true,true,:field,"
                "CAST(:config AS jsonb))"
            ).bindparams(
                id=ident, ord=order, purpose=purpose, typ=typ, prompt=prompt,
                help_text=help_text, field=field, config=config,
            )
        )

    opts = [
        ('11111111-1111-4111-8111-111111111111', 'aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa', 'student', 'Student', 0),
        ('11111111-1111-4111-8111-111111111111', 'bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb', 'provider', 'Education / Service Provider', 1),
        ('22222222-2222-4222-8222-222222222222', 'cccccccc-cccc-4ccc-8ccc-cccccccccccc', 'ai', 'Artificial Intelligence', 0),
        ('22222222-2222-4222-8222-222222222222', 'dddddddd-dddd-4ddd-8ddd-dddddddddddd', 'web', 'Web Development', 1),
        ('22222222-2222-4222-8222-222222222222', 'eeeeeeee-eeee-4eee-8eee-eeeeeeeeeeee', 'data', 'Data Science', 2),
        ('22222222-2222-4222-8222-222222222222', 'ffffffff-ffff-4fff-8fff-ffffffffffff', 'cybersecurity', 'Cybersecurity', 3),
        ('22222222-2222-4222-8222-222222222222', '12121212-1212-4121-8121-121212121212', 'mobile', 'Mobile Development', 4),
        ('33333333-3333-4333-8333-333333333333', '13131313-1313-4131-8131-131313131313', '1', '1st Year', 0),
        ('33333333-3333-4333-8333-333333333333', '14141414-1414-4141-8141-141414141414', '2', '2nd Year', 1),
        ('33333333-3333-4333-8333-333333333333', '15151515-1515-4151-8151-151515151515', '3', '3rd Year', 2),
        ('33333333-3333-4333-8333-333333333333', '16161616-1616-4161-8161-161616161616', '4', '4th Year', 3),
        ('55555555-5555-4555-8555-555555555555', '17171717-1717-4171-8171-171717171717', 'online', 'Online', 0),
        ('55555555-5555-4555-8555-555555555555', '18181818-1818-4181-8181-181818181818', 'offline', 'Offline', 1),
        ('55555555-5555-4555-8555-555555555555', '19191919-1919-4191-8191-191919191919', 'hybrid', 'Hybrid', 2),
    ]
    for qid, oid, val, label, order in opts:
        op.execute(
            sa.text(
                "INSERT INTO questionnaire_options "
                "(id,question_id,option_value,option_label,display_order,is_active) "
                "VALUES (CAST(:id AS uuid),CAST(:qid AS uuid),:val,:label,:ord,true)"
            ).bindparams(id=oid, qid=qid, val=val, label=label, ord=order)
        )


def downgrade():
    op.drop_index('ix_student_profiles_user_id', table_name='student_profiles')
    op.drop_table('student_profiles')
    op.drop_table('user_questionnaire_status')
    op.drop_index('ix_user_questionnaire_responses_user_id', table_name='user_questionnaire_responses')
    op.drop_table('user_questionnaire_responses')
    op.drop_table('questionnaire_options')
    op.drop_table('questionnaire_questions')
    op.drop_table('questionnaire_meta')