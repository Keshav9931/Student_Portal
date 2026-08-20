import uuid
from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class UserOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    full_name: str
    email: str
    roles: str
    is_verified: bool
    is_active: bool
    created_at: datetime
    avatar_url: Optional[str] = None
    # Status only -- the TOTP secret itself is never included in any
    # API response, here or elsewhere.
    totp_enabled: bool = False
