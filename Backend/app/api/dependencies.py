from typing import Any

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.security import decode_access_token, is_token_revoked
from app.database import crud
from app.database.database import get_db
from app.database.models import User

bearer_scheme = HTTPBearer(auto_error=False)  # reads Authorization: Bearer <token> & enables /docs Authorize button


def _unauthorized(detail: str = "Could not validate credentials.") -> HTTPException:  # helper for consistent 401 errors
    return HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail=detail, headers={"WWW-Authenticate": "Bearer"})


def get_token_payload(credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme)) -> dict[str, Any]:  # verify JWT & check revocation
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise _unauthorized("Missing or invalid authorization token.")

    try:
        payload = decode_access_token(credentials.credentials)
    except jwt.ExpiredSignatureError as exc:
        raise _unauthorized("Token has expired.") from exc
    except jwt.InvalidTokenError as exc:
        raise _unauthorized("Invalid authentication token.") from exc

    jti = payload.get("jti")
    if not jti or is_token_revoked(jti):
        raise _unauthorized("Token has been revoked.")

    return payload


def get_current_user(payload: dict[str, Any] = Depends(get_token_payload), db: Session = Depends(get_db)) -> User:  # load logged-in User from JWT
    sub = payload.get("sub")
    if sub is None:
        raise _unauthorized("Invalid token payload.")

    try:
        user_id = int(sub)
    except ValueError as exc:
        raise _unauthorized("Invalid token subject.") from exc

    user = crud.get_user_by_id(db, user_id=user_id)
    if user is None:
        raise _unauthorized("User not found.")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="User account is inactive.")

    return user
