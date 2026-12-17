"""Auth-related Pydantic schemas."""
from datetime import datetime
from typing import Annotated

from pydantic import BaseModel, EmailStr, StringConstraints

# Checking a password takes real work, so nobody gets to send a huge one.
Password = Annotated[str, StringConstraints(max_length=256)]
NewPassword = Annotated[str, StringConstraints(min_length=8, max_length=256)]


class UserCreate(BaseModel):
    """Schema for user registration."""

    email: EmailStr
    password: NewPassword
    full_name: Annotated[str, StringConstraints(max_length=255)] | None = None


class UserLogin(BaseModel):
    email: EmailStr
    password: Password


class ForgotPassword(BaseModel):
    email: EmailStr


class ResetPassword(BaseModel):
    token: Annotated[str, StringConstraints(max_length=1000)]
    password: NewPassword


class AccountDelete(BaseModel):
    """The password again, so an unlocked phone isn't enough to delete everything."""

    password: Password


class UserResponse(BaseModel):
    """Schema for user in responses."""

    id: int
    email: str
    full_name: str | None
    created_at: datetime

    model_config = {"from_attributes": True}


class Token(BaseModel):
    """JWT token response."""

    access_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds


class TokenData(BaseModel):
    """Data extracted from JWT."""

    user_id: int
    email: str
