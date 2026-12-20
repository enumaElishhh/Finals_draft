# SECURITY: password hashing, login tokens, and the "who is calling?" check.

import hashlib
import secrets

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from slowapi import Limiter
from slowapi.util import get_remote_address
from sqlmodel import Session

from .database import get_session
from .models import Token, User

# Rate limiter (from the slides): counts requests per IP address.
# Too many requests = error 429. We use it on login and register.
limiter = Limiter(key_func=get_remote_address, strategy="fixed-window",
                  storage_uri="memory://", enabled=True)

# Reads the header   Authorization: Bearer <token>
# (This also adds the "Authorize" button in /docs.)
bearer = HTTPBearer(auto_error=False)


# PASSWORDS (from the slides: "passwords should not be stored in plaintext")
# A hash is one-way: you cannot turn it back into the password.
# The salt is random text, so two people with the same password get different hashes.
def make_salt():
    return secrets.token_hex(8)


def hash_password(password, salt):
    return hashlib.sha256((salt + password).encode()).hexdigest()


def make_token(session: Session, user: User):
    token = secrets.token_urlsafe(32)   # long random text, impossible to guess
    session.add(Token(token=token, user_id=user.id))
    session.commit()
    return token


# AUTHENTICATION = "Who are you?"
# Every route that has  user: User = Depends(get_current_user)  needs a valid token.
def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer),
    session: Session = Depends(get_session),
) -> User:
    row = session.get(Token, credentials.credentials) if credentials else None
    user = session.get(User, row.user_id) if row else None
    if user is None:
        raise HTTPException(status_code=401, detail="Please log in first.")
    return user
