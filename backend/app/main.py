import logging

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.router import api_router
from app.core.config import settings
from app.core.exceptions import register_exception_handlers

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
# Make sure nothing sensitive ever gets logged, even by accident.
logging.getLogger("uvicorn.access").addFilter(
    lambda record: "password" not in record.getMessage().lower()
    and "otp" not in record.getMessage().lower()
)

app = FastAPI(
    title=settings.PROJECT_NAME,
    version="1.0.0",
    description="Local, self-hosted authentication service for the Student Portal "
    "(JWT access/refresh tokens, email OTP verification, forgot/reset password, "
    "optional login 2FA). No third-party auth providers.",
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_tags=[
        {"name": "Authentication", "description": "Register, login, OTP verification, tokens."},
        {"name": "Users", "description": "Authenticated user endpoints."},
    ],
)

register_exception_handlers(app)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix=settings.API_V1_PREFIX)


@app.get("/health", tags=["Health"])
async def health_check():
    return {"status": "ok"}
