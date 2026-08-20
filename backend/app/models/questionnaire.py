import uuid
from datetime import datetime
from typing import Any
from sqlalchemy import Boolean, DateTime, ForeignKey, Integer, JSON, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship
from app.db.base_class import Base

class QuestionnaireQuestion(Base):
    __tablename__ = 'questionnaire_questions'
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    questionnaire_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    display_order: Mapped[int] = mapped_column(Integer, nullable=False)
    purpose: Mapped[str] = mapped_column(String(30), nullable=False)
    question_type: Mapped[str] = mapped_column(String(30), nullable=False)
    prompt_text: Mapped[str] = mapped_column(String(500), nullable=False)
    help_text: Mapped[str | None] = mapped_column(String(500), nullable=True)
    is_required: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    maps_to_profile_field: Mapped[str | None] = mapped_column(String(120), nullable=True)
    config: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False, default=dict)
    depends_on_question_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey('questionnaire_questions.id'), nullable=True)
    depends_on_answer_value: Mapped[str | None] = mapped_column(String(200), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    updated_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow, onupdate=datetime.utcnow)
    options: Mapped[list['QuestionnaireOption']] = relationship(back_populates='question', cascade='all, delete-orphan', order_by='QuestionnaireOption.display_order')

class QuestionnaireOption(Base):
    __tablename__ = 'questionnaire_options'
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    question_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('questionnaire_questions.id', ondelete='CASCADE'), nullable=False)
    option_value: Mapped[str] = mapped_column(String(120), nullable=False)
    option_label: Mapped[str] = mapped_column(String(200), nullable=False)
    display_order: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    question: Mapped[QuestionnaireQuestion] = relationship(back_populates='options')

class UserQuestionnaireResponse(Base):
    __tablename__ = 'user_questionnaire_responses'
    id: Mapped[uuid.UUID] = mapped_column(primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True)
    question_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('questionnaire_questions.id'), nullable=False)
    questionnaire_version: Mapped[int] = mapped_column(Integer, nullable=False)
    answer_value: Mapped[Any] = mapped_column(JSON, nullable=False)
    answer_text_other: Mapped[str | None] = mapped_column(Text, nullable=True)
    answered_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)

class QuestionnaireMeta(Base):
    __tablename__ = 'questionnaire_meta'
    id: Mapped[int] = mapped_column(Integer, primary_key=True, default=1)
    active_version: Mapped[int] = mapped_column(Integer, nullable=False, default=1)

class UserQuestionnaireStatus(Base):
    __tablename__ = 'user_questionnaire_status'
    user_id: Mapped[uuid.UUID] = mapped_column(ForeignKey('users.id', ondelete='CASCADE'), primary_key=True)
    questionnaire_version: Mapped[int] = mapped_column(Integer, nullable=False)
    current_question_order: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    is_complete: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=datetime.utcnow)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
