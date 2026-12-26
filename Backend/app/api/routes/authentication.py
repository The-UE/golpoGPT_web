from typing import Any

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.dependencies import get_current_user, get_token_payload
from app.core.config import settings
from app.core.security import create_access_token, hash_password, revoke_token, verify_password
from app.database import crud
from app.database.database import get_db
from app.database.models import User
from app.schemas.authentication_schema import (
    AuthMessageResponse,
    TokenResponse,
    UserLoginRequest,
    UserRegisterRequest,
    UserResponse,
)

# All routes here start with /auth (e.g. /auth/register, /auth/login)
router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=UserResponse, status_code=status.HTTP_201_CREATED)
def register(request: UserRegisterRequest, db: Session = Depends(get_db)) -> UserResponse:  # create new user with Argon2 password
    if crud.get_user_by_username(db, request.username) is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Username is already taken.")

    if crud.get_user_by_email(db, request.email) is not None:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Email is already registered.")

    hashed_pw = hash_password(request.password)
    user = crud.create_user(db, username=request.username, email=request.email, hashed_password=hashed_pw)
    return UserResponse.model_validate(user)


@router.post("/login", response_model=TokenResponse)
def login(request: UserLoginRequest, db: Session = Depends(get_db)) -> TokenResponse:  # verify credentials & issue JWT
    identifier = request.username_or_email.strip()
    user = (
        crud.get_user_by_email(db, identifier)
        if "@" in identifier
        else crud.get_user_by_username(db, identifier)
    )

    # Use the same generic error whether user is missing or password is wrong (prevents account enumeration)
    if user is None or not verify_password(request.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username/email or password.",
        )

    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User account is inactive.")

    access_token = create_access_token(user_id=user.id, username=user.username)
    return TokenResponse(
        access_token=access_token,
        token_type="bearer",
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=UserResponse.model_validate(user),
    )


@router.post("/logout", response_model=AuthMessageResponse)
def logout(payload: dict[str, Any] = Depends(get_token_payload)) -> AuthMessageResponse:  # revoke active JWT jti
    revoke_token(jti=payload["jti"], exp=payload["exp"])
    return AuthMessageResponse(message="Logged out successfully.")


@router.get("/me", response_model=UserResponse)
def get_me(current_user: User = Depends(get_current_user)) -> UserResponse:  # return currently logged-in user
    return UserResponse.model_validate(current_user)