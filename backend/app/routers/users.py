# USERS ROUTER: view a profile, edit my profile, delete my account
# The "/me" routes come first so "me" is not mistaken for a username.

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy import or_
from sqlmodel import Session, select

from ..database import get_session
from ..models import Comment, Post, Token, User, Vote
from ..security import get_current_user
from .auth import find_user, user_info
from .posts import can_see, comment_out, post_out

router = APIRouter(prefix="/api/users", tags=["users"])


class ProfileIn(BaseModel):
    display_name: str = Field(min_length=1, max_length=40)
    bio: str = Field(default="", max_length=300)
    is_private: bool = False


@router.put("/me", summary="Edit my profile")
def edit_me(data: ProfileIn, user: User = Depends(get_current_user),
            session: Session = Depends(get_session)):
    user.display_name = data.display_name.strip()
    user.bio = data.bio.strip()
    user.is_private = data.is_private
    session.add(user)
    session.commit()
    return user_info(user)


@router.delete("/me", status_code=204, summary="Delete my account and everything I posted")
def delete_me(user: User = Depends(get_current_user), session: Session = Depends(get_session)):
    my_post_ids = [p.id for p in session.exec(select(Post).where(Post.author_id == user.id)).all()]
    rows = list(session.exec(select(Comment).where(or_(Comment.author_id == user.id,
                                                       Comment.post_id.in_(my_post_ids)))).all())
    rows += session.exec(select(Vote).where(or_(Vote.user_id == user.id, Vote.post_id.in_(my_post_ids)))).all()
    rows += session.exec(select(Post).where(Post.author_id == user.id)).all()
    rows += session.exec(select(Token).where(Token.user_id == user.id)).all()
    for row in rows:
        session.delete(row)
    session.flush()   # delete these first, then the user
    session.delete(user)
    session.commit()
    return Response(status_code=204)


@router.get("/{username}", summary="View a profile with its posts and comments")
def read_profile(username: str, me: User = Depends(get_current_user),
                 session: Session = Depends(get_session)):
    target = find_user(session, username)
    if target is None:
        raise HTTPException(status_code=404, detail="User not found.")

    # AUTHORIZATION RULE: a private profile only shows its name to other people.
    if target.is_private and target.id != me.id:
        return {"id": target.id, "username": target.username, "display_name": target.display_name,
                "is_private": True, "hidden": True}

    posts = [p for p in session.exec(select(Post).where(Post.author_id == target.id)
                                     .order_by(Post.created_at.desc())).all() if can_see(p, me)]
    comments = [c for c in session.exec(select(Comment).where(Comment.author_id == target.id)
                                        .order_by(Comment.created_at.desc())).all()
                if can_see(session.get(Post, c.post_id), me)]
    post_list = [post_out(session, p, me) for p in posts]
    return {
        **user_info(target),
        "hidden": False,
        "is_own": target.id == me.id,
        "post_count": len(post_list),
        "comment_count": len(comments),
        "score": sum(p["score"] for p in post_list if p["audience"] == "everyone"),
        "posts": post_list,
        "comments": [comment_out(session, c) for c in comments],
    }
