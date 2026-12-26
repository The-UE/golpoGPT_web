from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class UserRegisterRequest(BaseModel):  # POST /auth/register (input validation)
    username: str = Field(..., min_length=3, max_length=50, pattern=r"^[a-zA-Z0-9_.-]+$")
    email: str = Field(..., min_length=5, max_length=255, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
    password: str = Field(..., min_length=8, max_length=128)


class UserLoginRequest(BaseModel):  # POST /auth/login (accepts either username or email)
    username_or_email: str = Field(..., min_length=3, max_length=255)
    password: str = Field(..., min_length=1, max_length=128)


class UserResponse(BaseModel):  # safe public user profile (never exposes hashed_password)
    model_config = ConfigDict(from_attributes=True)

    id: int
    username: str
    email: str
    is_active: bool
    created_at: datetime


class TokenResponse(BaseModel):  # POST /auth/login response with JWT + user info
    access_token: str
    token_type: str = "bearer"
    expires_in: int  # seconds until token expires
    user: UserResponse


class AuthMessageResponse(BaseModel):  # POST /auth/logout confirmation message
    message: str