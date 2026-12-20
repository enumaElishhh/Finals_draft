# MODELS
# Each class with table=True is a table in the database.

import time
from typing import Optional

from sqlmodel import Field, SQLModel


def now_ms():
    # Same as Date.now() in JavaScript (milliseconds).
    return int(time.time() * 1000)


class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    username: str
    display_name: str
    bio: str = ""
    is_private: bool = False
    salt: str            # random text mixed into the password before hashing
    password_hash: str   # we never store the real password
    created_at: int = Field(default_factory=now_ms)


class Token(SQLModel, table=True):
    # One row = one login. The browser keeps the token and sends it with every request.
    token: str = Field(primary_key=True)
    user_id: int = Field(foreign_key="user.id")


class Post(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    author_id: int = Field(foreign_key="user.id")
    topic: str
    title: str
    body: str = ""
    audience: str = "everyone"   # "everyone" or "me" (only the author sees it)
    created_at: int = Field(default_factory=now_ms)


class Vote(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    post_id: int = Field(foreign_key="post.id")
    user_id: int = Field(foreign_key="user.id")
    value: int           # 1 = upvote, -1 = downvote


class Comment(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    post_id: int = Field(foreign_key="post.id")
    author_id: int = Field(foreign_key="user.id")
    text: str
    created_at: int = Field(default_factory=now_ms)
