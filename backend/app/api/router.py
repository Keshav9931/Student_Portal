from fastapi import APIRouter
from app.api.routes import auth, users, questionnaire
api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(questionnaire.router)
