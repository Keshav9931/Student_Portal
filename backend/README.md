# Student Portal — Auth Service (Backend)

Local, self-hosted authentication for the Student Portal. No Firebase, Supabase,
or Auth0 — everything (password hashing, JWT, email OTP) runs in this FastAPI service.

## Stack
FastAPI · PostgreSQL (Docker) · SQLAlchemy 2.0 (async) · Alembic · Argon2 · JWT (access + refresh) · Email OTP (SMTP)

## Features
- Register / Login / Logout
- Sign in with Google (`POST /auth/google`) — verifies Google's ID token server-side,
  links it to an existing account by email or creates a new (pre-verified) one
- Argon2 password hashing (never stored in plaintext)
- JWT access tokens (short-lived) + refresh tokens (rotated + revocable, stored hashed in DB)
- Email OTP verification on signup
- Forgot / reset password via OTP
- Optional login 2FA via email OTP (`ENABLE_LOGIN_2FA` env flag)
- OTP expiration, attempt limits, and resend cooldown
- Generic forgot-password responses (no account enumeration)
- Global exception handling, no secrets/passwords/OTPs ever logged

## 1. Configure environment
```bash
cp .env.example .env
```
Edit `.env` and set:
- `POSTGRES_PASSWORD`, `DATABASE_URL` (must match the Postgres password)
- `JWT_SECRET_KEY` — generate one with: `python -c "import secrets; print(secrets.token_urlsafe(64))"`
- `SMTP_HOST` / `SMTP_PORT` / `SMTP_USERNAME` / `SMTP_PASSWORD` / `EMAIL_FROM`
  - Gmail: use an **App Password** (not your normal password), `SMTP_HOST=smtp.gmail.com`, `SMTP_PORT=587`
- `CORS_ORIGINS` — add your Expo dev URL(s), e.g. `http://localhost:19006,http://localhost:8081`
- `GOOGLE_CLIENT_ID_WEB` / `GOOGLE_CLIENT_ID_IOS` / `GOOGLE_CLIENT_ID_ANDROID` — optional, only needed
  for "Sign in with Google". See `frontend/README.md` → "Google Sign-In setup" for how to get these.
  `/auth/google` returns `501 Not Implemented` until at least one is set.

## 2. Start PostgreSQL + the API
```bash
docker compose up -d --build
```
This starts Postgres, waits for it to be healthy, runs `alembic upgrade head`, then starts Uvicorn on `http://localhost:8000`.

## 3. Create the first migration
The project ships without a migration file — Alembic autogenerates it against your models the first time:
```bash
docker compose exec backend alembic revision --autogenerate -m "initial migration"
docker compose exec backend alembic upgrade head
```
(If you changed models later, repeat the same two commands to create and apply a new migration. Never rely on `Base.metadata.create_all()` in production — that's what Alembic is for.)

## 4. Apply the Google Sign-In migration
Adds a nullable `google_id` column and makes `password_hash` nullable (Google-only accounts
don't have a local password). If your DB is already running:
```bash
docker compose exec backend alembic upgrade head
```

## 5. Explore the API
- Swagger UI: http://localhost:8000/docs
- ReDoc: http://localhost:8000/redoc

## Auth flow
```
Register  ──▶  is_verified=false, OTP emailed
Verify OTP ──▶  is_verified=true
Login (email+password) ──▶  [2FA off] tokens issued
                         └─▶ [2FA on]  OTP emailed ──▶ Verify OTP ──▶ tokens issued
Access protected route ──▶  Authorization: Bearer <access_token>
Access token expires ──▶  POST /auth/refresh with refresh_token ──▶ new pair issued, old one revoked
Logout ──▶  refresh_token revoked in DB (access token just expires naturally)

Forgot password ──▶ OTP emailed ──▶ Verify OTP ──▶ short-lived reset_token
Reset password ──▶ reset_token + new password ──▶ password updated, all refresh tokens revoked
```

## Endpoint table

| Method | Path | Auth | Description |
|---|---|---|---|
| POST | /api/v1/auth/register | – | Create account, sends verification OTP |
| POST | /api/v1/auth/verify-email | – | Verify email with OTP |
| POST | /api/v1/auth/resend-otp | – | Resend OTP (rate-limited) |
| POST | /api/v1/auth/login | – | Login; returns tokens or `otp_required` |
| POST | /api/v1/auth/verify-login-otp | – | Complete 2FA login |
| POST | /api/v1/auth/refresh | – | Rotate refresh token, get new access token |
| POST | /api/v1/auth/logout | – | Revoke a refresh token |
| POST | /api/v1/auth/forgot-password | – | Request password reset OTP (generic response) |
| POST | /api/v1/auth/verify-reset-otp | – | Exchange OTP for a reset token |
| POST | /api/v1/auth/reset-password | – | Set new password with reset token |
| GET | /api/v1/users/me | Bearer | Current authenticated user |
| GET | /health | – | Liveness check |

## Running locally without Docker (optional)
```bash
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload
```
(Requires a Postgres instance reachable at your `DATABASE_URL`.)

## Security notes
- Passwords hashed with Argon2 (`passlib`)
- Refresh tokens and OTPs stored as SHA-256 hashes, never in plaintext
- Refresh token rotation: every `/refresh` call revokes the old token and issues a new pair
- All endpoints validate input via Pydantic; 401 = not authenticated, 403 = authenticated but not allowed
- No password/OTP/token values are ever written to logs
