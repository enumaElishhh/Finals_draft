# AUTH ROUTER: register, login, logout, me

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.security import HTTPAuthorizationCredentials
from pydantic import BaseModel, Field
from sqlalchemy import func
from sqlmodel import Session, select

from ..database import get_session
from ..models import Token, User
from ..security import (bearer, get_current_user, hash_password, limiter, make_salt, make_token)

router = APIRouter(prefix="/api/auth", tags=["auth"])


class RegisterIn(BaseModel):
    username: str = Field(pattern=r"^[A-Za-z0-9_]{3,20}$")
    password: str = Field(min_length=8, max_length=100)
    display_name: str = Field(default="", max_length=40)


class LoginIn(BaseModel):
    username: str
    password: str


def user_info(user: User):
    # What we send back about a user. The password hash is NEVER included.
    return {"id": user.id, "username": user.username, "display_name": user.display_name,
            "bio": user.bio, "is_private": user.is_private, "created_at": user.created_at}


def find_user(session: Session, username: str):
    # Case does not matter: "Juan" and "juan" are the same person.
    return session.exec(select(User).where(func.lower(User.username) == username.lower())).first()


@router.post("/register", status_code=201, summary="Create an account")
@limiter.limit("5/minute")
def register(request: Request, data: RegisterIn, session: Session = Depends(get_session)):
    if find_user(session, data.username):
        raise HTTPException(status_code=409, detail="That username is already taken.")
    salt = make_salt()
    user = User(username=data.username, display_name=data.display_name.strip() or data.username,
                salt=salt, password_hash=hash_password(data.password, salt))
    session.add(user)
    session.commit()
    session.refresh(user)
    return {"access_token": make_token(session, user), "user": user_info(user)}


@router.post("/login", summary="Log in and get a token")
@limiter.limit("5/minute")
def login(request: Request, data: LoginIn, session: Session = Depends(get_session)):
    user = find_user(session, data.username)
    # Same message for a wrong username or a wrong password, so attackers learn nothing.
    if user is None or user.password_hash != hash_password(data.password, user.salt):
        raise HTTPException(status_code=401, detail="Wrong username or password.")
    return {"access_token": make_token(session, user), "user": user_info(user)}


@router.post("/logout", status_code=204, summary="Log out")
def logout(user: User = Depends(get_current_user),
           credentials: HTTPAuthorizationCredentials = Depends(bearer),
           session: Session = Depends(get_session)):
    session.delete(session.get(Token, credentials.credentials))   # the token stops working
    session.commit()
    return Response(status_code=204)


@router.get("/me", summary="Who am I?")
def me(user: User = Depends(get_current_user)):
    return user_info(user)
