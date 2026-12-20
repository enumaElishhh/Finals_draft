# POSTS ROUTER: posts, votes and comments

from typing import Literal, Optional

from fastapi import APIRouter, Depends, HTTPException, Response
from pydantic import BaseModel, Field
from sqlalchemy import or_
from sqlmodel import Session, select

from ..database import get_session
from ..models import Comment, Post, User, Vote
from ..security import get_current_user

router = APIRouter(prefix="/api", tags=["posts"])

Topic = Literal["General", "Privacy", "Tech", "Art", "Music", "Life", "Questions"]


class PostIn(BaseModel):
    topic: Topic
    title: str = Field(min_length=1, max_length=120)
    body: str = Field(default="", max_length=1000)
    audience: Literal["everyone", "me"] = "everyone"


class VoteIn(BaseModel):
    value: Literal[1, -1]


class CommentIn(BaseModel):
    text: str = Field(min_length=1, max_length=500)


# ---------- helpers (used here and in users.py) ----------
def can_see(post: Post, me: User):
    # AUTHORIZATION RULE: an "only me" post can only be seen by its author.
    return post.audience == "everyone" or post.author_id == me.id


def post_out(session: Session, post: Post, me: User):
    votes = session.exec(select(Vote).where(Vote.post_id == post.id)).all()
    comments = session.exec(select(Comment).where(Comment.post_id == post.id)).all()
    return {
        "id": post.id, "author_id": post.author_id,
        "author_username": session.get(User, post.author_id).username,
        "topic": post.topic, "title": post.title, "body": post.body,
        "audience": post.audience, "created_at": post.created_at,
        "score": sum(v.value for v in votes),
        "my_vote": next((v.value for v in votes if v.user_id == me.id), 0),
        "comment_count": len(comments),
    }


def comment_out(session: Session, comment: Comment):
    return {
        "id": comment.id, "post_id": comment.post_id,
        "post_title": session.get(Post, comment.post_id).title,
        "author_id": comment.author_id,
        "author_username": session.get(User, comment.author_id).username,
        "text": comment.text, "created_at": comment.created_at,
    }


def get_post_or_404(session: Session, post_id: int, me: User):
    post = session.get(Post, post_id)
    # Hidden posts also give 404, so nobody can tell they exist.
    if post is None or not can_see(post, me):
        raise HTTPException(status_code=404, detail="Post not found.")
    return post


# ---------- posts ----------
@router.get("/posts", summary="List the posts you can see")
def list_posts(topic: Optional[Topic] = None, user: User = Depends(get_current_user),
               session: Session = Depends(get_session)):
    statement = select(Post).where(or_(Post.audience == "everyone", Post.author_id == user.id))
    if topic:
        statement = statement.where(Post.topic == topic)
    posts = session.exec(statement.order_by(Post.created_at.desc())).all()
    return [post_out(session, p, user) for p in posts]


@router.post("/posts", status_code=201, summary="Create a post")
def create_post(data: PostIn, user: User = Depends(get_current_user),
                session: Session = Depends(get_session)):
    post = Post(author_id=user.id, topic=data.topic, title=data.title.strip(),
                body=data.body.strip(), audience=data.audience)
    session.add(post)
    session.commit()
    session.refresh(post)
    return post_out(session, post, user)


@router.get("/posts/{post_id}", summary="Read one post")
def read_post(post_id: int, user: User = Depends(get_current_user),
              session: Session = Depends(get_session)):
    return post_out(session, get_post_or_404(session, post_id, user), user)


@router.delete("/posts/{post_id}", status_code=204, summary="Delete my post")
def delete_post(post_id: int, user: User = Depends(get_current_user),
                session: Session = Depends(get_session)):
    post = get_post_or_404(session, post_id, user)
    if post.author_id != user.id:   # AUTHORIZATION RULE: only the owner can delete
        raise HTTPException(status_code=403, detail="You can only delete your own posts.")
    for row in session.exec(select(Comment).where(Comment.post_id == post_id)).all():
        session.delete(row)
    for row in session.exec(select(Vote).where(Vote.post_id == post_id)).all():
        session.delete(row)
    session.delete(post)
    session.commit()
    return Response(status_code=204)


@router.post("/posts/{post_id}/vote", summary="Upvote (1) or downvote (-1). Same vote again removes it.")
def vote(post_id: int, data: VoteIn, user: User = Depends(get_current_user),
         session: Session = Depends(get_session)):
    post = get_post_or_404(session, post_id, user)
    old = session.exec(select(Vote).where(Vote.post_id == post_id, Vote.user_id == user.id)).first()
    if old and old.value == data.value:
        session.delete(old)
    elif old:
        old.value = data.value
        session.add(old)
    else:
        session.add(Vote(post_id=post_id, user_id=user.id, value=data.value))
    session.commit()
    return post_out(session, post, user)


# ---------- comments ----------
@router.get("/posts/{post_id}/comments", summary="List the comments of a post")
def list_comments(post_id: int, user: User = Depends(get_current_user),
                  session: Session = Depends(get_session)):
    get_post_or_404(session, post_id, user)
    rows = session.exec(select(Comment).where(Comment.post_id == post_id).order_by(Comment.created_at)).all()
    return [comment_out(session, c) for c in rows]


@router.post("/posts/{post_id}/comments", status_code=201, summary="Add a comment")
def add_comment(post_id: int, data: CommentIn, user: User = Depends(get_current_user),
                session: Session = Depends(get_session)):
    get_post_or_404(session, post_id, user)
    comment = Comment(post_id=post_id, author_id=user.id, text=data.text.strip())
    session.add(comment)
    session.commit()
    session.refresh(comment)
    return comment_out(session, comment)


@router.delete("/comments/{comment_id}", status_code=204, summary="Delete my comment")
def delete_comment(comment_id: int, user: User = Depends(get_current_user),
                   session: Session = Depends(get_session)):
    comment = session.get(Comment, comment_id)
    if comment is None:
        raise HTTPException(status_code=404, detail="Comment not found.")
    if comment.author_id != user.id:   # AUTHORIZATION RULE: only the owner can delete
        raise HTTPException(status_code=403, detail="You can only delete your own comments.")
    session.delete(comment)
    session.commit()
    return Response(status_code=204)
