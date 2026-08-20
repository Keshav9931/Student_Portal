from datetime import datetime
from typing import Any
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload
from app.core.dependencies import get_current_active_user
from app.db.database import get_db
from app.models.questionnaire import QuestionnaireMeta, QuestionnaireQuestion, UserQuestionnaireResponse, UserQuestionnaireStatus
from app.models.student_profile import StudentProfile
from app.models.user import User
from app.schemas.questionnaire import AnswerSubmit, AnswerSubmitResult, QuestionOut, QuestionnaireProgressOut

router = APIRouter(prefix='/questionnaire', tags=['Questionnaire'])

async def _get_active_version(db):
    r = await db.execute(select(QuestionnaireMeta).where(QuestionnaireMeta.id == 1))
    meta = r.scalar_one_or_none()
    return meta.active_version if meta else 1

async def _get_or_create_status(db, user_id):
    r = await db.execute(select(UserQuestionnaireStatus).where(UserQuestionnaireStatus.user_id == user_id))
    row = r.scalar_one_or_none()
    if row is None:
        row = UserQuestionnaireStatus(user_id=user_id, questionnaire_version=await _get_active_version(db), current_question_order=1)
        db.add(row); await db.commit(); await db.refresh(row)
    return row

async def _next_visible_question(db, user_id, from_order, version):
    r = await db.execute(select(QuestionnaireQuestion).options(selectinload(QuestionnaireQuestion.options)).where(
        QuestionnaireQuestion.display_order >= from_order,
        QuestionnaireQuestion.questionnaire_version == version,
        QuestionnaireQuestion.is_active.is_(True),
    ).order_by(QuestionnaireQuestion.display_order))
    for q in r.scalars().unique().all():
        if q.depends_on_question_id is None: return q
        ar = await db.execute(select(UserQuestionnaireResponse).where(
            UserQuestionnaireResponse.user_id == user_id,
            UserQuestionnaireResponse.question_id == q.depends_on_question_id,
        ))
        answer = ar.scalar_one_or_none()
        if not answer: continue
        value = answer.answer_value
        if isinstance(value, list):
            if q.depends_on_answer_value in value: return q
        elif str(value) == str(q.depends_on_answer_value): return q
    return None

async def _write_profile_preference(db, user_id, field_name, value):
    r = await db.execute(select(StudentProfile).where(StudentProfile.user_id == user_id))
    profile = r.scalar_one_or_none()
    if profile is None:
        profile = StudentProfile(user_id=user_id, preferences={}); db.add(profile); await db.flush()
    prefs = dict(profile.preferences or {}); prefs[field_name] = value; profile.preferences = prefs

def _empty(value): return value is None or value == '' or value == []

def _apply_role(user: User, value: Any):
    if value not in ('student', 'provider'):
        raise HTTPException(status_code=422, detail='Choose Student or Provider.')
    user.roles = value

@router.get('/next', response_model=QuestionnaireProgressOut)
async def get_next_question(db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    status = await _get_or_create_status(db, current_user.id)
    r = await db.execute(select(func.count()).select_from(QuestionnaireQuestion).where(
        QuestionnaireQuestion.questionnaire_version == status.questionnaire_version,
        QuestionnaireQuestion.is_active.is_(True)))
    total = r.scalar_one()
    if status.is_complete:
        return QuestionnaireProgressOut(total_questions=total, current_question_order=status.current_question_order, is_complete=True)
    q = await _next_visible_question(db, current_user.id, status.current_question_order, status.questionnaire_version)
    if q is None:
        status.is_complete = True; status.completed_at = datetime.utcnow(); await db.commit()
        return QuestionnaireProgressOut(total_questions=total, current_question_order=status.current_question_order, is_complete=True)
    return QuestionnaireProgressOut(total_questions=total, current_question_order=q.display_order, is_complete=False, next_question=QuestionOut.model_validate(q))

@router.post('/answer', response_model=AnswerSubmitResult)
async def submit_answer(payload: AnswerSubmit, db: AsyncSession = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    status = await _get_or_create_status(db, current_user.id)
    try: question_id = UUID(payload.question_id)
    except ValueError: raise HTTPException(status_code=422, detail='Invalid question id.')
    r = await db.execute(select(QuestionnaireQuestion).where(QuestionnaireQuestion.id == question_id))
    q = r.scalar_one_or_none()
    if q is None or not q.is_active: raise HTTPException(status_code=404, detail='Question not found')
    if q.questionnaire_version != status.questionnaire_version: raise HTTPException(status_code=409, detail='Questionnaire version mismatch.')
    if q.is_required and _empty(payload.answer_value): raise HTTPException(status_code=422, detail='This question is required')
    r = await db.execute(select(UserQuestionnaireResponse).where(UserQuestionnaireResponse.user_id == current_user.id, UserQuestionnaireResponse.question_id == q.id))
    existing = r.scalar_one_or_none()
    if existing:
        existing.answer_value = payload.answer_value; existing.answer_text_other = payload.answer_text_other; existing.answered_at = datetime.utcnow()
    else:
        db.add(UserQuestionnaireResponse(user_id=current_user.id, question_id=q.id, questionnaire_version=status.questionnaire_version, answer_value=payload.answer_value, answer_text_other=payload.answer_text_other))
    if q.maps_to_profile_field == 'account_role': _apply_role(current_user, payload.answer_value)
    elif q.maps_to_profile_field: await _write_profile_preference(db, current_user.id, q.maps_to_profile_field, payload.answer_value)
    status.current_question_order = q.display_order + 1
    await db.commit()
    next_q = await _next_visible_question(db, current_user.id, status.current_question_order, status.questionnaire_version)
    if next_q is None:
        status.is_complete = True; status.completed_at = datetime.utcnow(); await db.commit()
        return AnswerSubmitResult(accepted=True, is_complete=True)
    return AnswerSubmitResult(accepted=True, next_question=QuestionOut.model_validate(next_q), is_complete=False)
