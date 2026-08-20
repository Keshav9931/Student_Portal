from typing import Any
from uuid import UUID
from pydantic import BaseModel, Field

class OptionOut(BaseModel):
    id: UUID
    option_value: str
    option_label: str
    class Config: from_attributes = True

class QuestionOut(BaseModel):
    id: UUID
    display_order: int
    question_type: str
    prompt_text: str
    help_text: str | None = None
    is_required: bool
    config: dict[str, Any] = Field(default_factory=dict)
    options: list[OptionOut] = Field(default_factory=list)
    class Config: from_attributes = True

class QuestionnaireProgressOut(BaseModel):
    total_questions: int
    current_question_order: int
    is_complete: bool
    next_question: QuestionOut | None = None

class AnswerSubmit(BaseModel):
    question_id: str
    answer_value: Any
    answer_text_other: str | None = None

class AnswerSubmitResult(BaseModel):
    accepted: bool
    next_question: QuestionOut | None = None
    is_complete: bool
