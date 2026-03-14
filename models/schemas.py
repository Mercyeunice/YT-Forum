from pydantic import BaseModel
from typing import Optional
from datetime import datetime


# ── Post Schemas ──────────────────────────────────────────────

class PostCreate(BaseModel):
    title: str
    body: Optional[str] = ""
    image_url: Optional[str] = ""
    flair: Optional[str] = "Discussion"


class PostResponse(BaseModel):
    id: str
    author_id: str
    title: str
    body: str
    image_url: str
    flair: str
    vote_count: int
    comment_count: int
    created_at: str
    author_username: Optional[str] = ""
    author_avatar: Optional[str] = ""
    user_vote: Optional[int] = 0


# ── Comment Schemas ───────────────────────────────────────────

class CommentCreate(BaseModel):
    body: str


class CommentResponse(BaseModel):
    id: str
    post_id: str
    author_id: str
    body: str
    created_at: str
    author_username: Optional[str] = ""
    author_avatar: Optional[str] = ""


# ── Vote Schemas ──────────────────────────────────────────────

class VoteCreate(BaseModel):
    value: int  # 1 or -1


# ── Profile Schemas ───────────────────────────────────────────

class ProfileUpdate(BaseModel):
    username: Optional[str] = None
    avatar_url: Optional[str] = None
    bio: Optional[str] = None


class ProfileResponse(BaseModel):
    id: str
    username: str
    avatar_url: str
    bio: str
    karma: int
    created_at: str
