import threading 
import uuid
from datetime import datetime,timedelta,timezone
from typing import Any ,Optional

import jwt 
from pwdlib import PasswordHash

from app.core.config import settings

_password_hasher=PasswordHash.recommended()  #Argon2id
_revoked_tokens: dict[str,float]={}
_revoked_lock = threading.Lock()


# password methods 
def hash_password(plain_password:str)->str:
    return _password_hasher.hash(plain_password)


def verify_password(plain_password:str,hashed_password:str)->bool:
    
    try :
        return _password_hasher.verify(plain_password,hashed_password)
    
    except Exception: 
        return False
    


#JWT Acess Tokens 

def create_access_token(user_id: int, username: str, expires_delta: Optional[timedelta] = None) -> str:
    now = datetime.now(timezone.utc)
    expire = now + (expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES))

    payload = {
        "sub": str(user_id),
        "username": username,
        "jti": uuid.uuid4().hex,
        "iat": now,
        "exp": expire,
    }

    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.JWT_ALGORITHM)

def decode_access_token(token: str) -> dict[str, Any]:  # verifies JWT sign and expire and returns the payload dict
    return jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.JWT_ALGORITHM])



# Log out token revocation

def _prune_expired_revocations(now_ts: float) -> None:
    expired_jtis = [jti for jti, exp in _revoked_tokens.items() if exp <= now_ts]
    for jti in expired_jtis:
        del _revoked_tokens[jti]


def revoke_token(jti: str, exp: float) -> None:
    now_ts = datetime.now(timezone.utc).timestamp()
    with _revoked_lock:
        _prune_expired_revocations(now_ts)
        _revoked_tokens[jti] = float(exp)

def is_token_revoked(jti: str) -> bool:  # return True if token was invalidated by /logout
    now_ts = datetime.now(timezone.utc).timestamp()
    with _revoked_lock:
        _prune_expired_revocations(now_ts)
        return jti in _revoked_tokens
