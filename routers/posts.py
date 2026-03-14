from fastapi import APIRouter, Depends, HTTPException, status, Query
from typing import Optional
from utils.supabase_client import supabase
from utils.auth import get_current_user
from models.schemas import PostCreate, PostResponse, VoteCreate

router = APIRouter(prefix="/api/posts", tags=["Posts"])


@router.get("")
def list_posts(
    sort: str = Query("new", enum=["new", "top", "hot"]),
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=50),
    user: Optional[dict] = None,
):
    """List posts with sorting and pagination."""
    offset = (page - 1) * limit

    query = supabase.table("posts").select(
        "*, profiles!posts_author_id_fkey(username, avatar_url)"
    )

    if sort == "top":
        query = query.order("vote_count", desc=True)
    elif sort == "hot":
        query = query.order("vote_count", desc=True).order("created_at", desc=True)
    else:
        query = query.order("created_at", desc=True)

    result = query.range(offset, offset + limit - 1).execute()
    
    posts = []
    for post in result.data:
        profile = post.pop("profiles", {}) or {}
        post["author_username"] = profile.get("username", "")
        post["author_avatar"] = profile.get("avatar_url", "")
        post["user_vote"] = 0
        posts.append(post)

    return {"posts": posts, "page": page, "limit": limit}


@router.get("/{post_id}")
def get_post(post_id: str):
    """Get a single post by ID."""
    result = (
        supabase.table("posts")
        .select("*, profiles!posts_author_id_fkey(username, avatar_url)")
        .eq("id", post_id)
        .single()
        .execute()
    )

    if not result.data:
        raise HTTPException(status_code=404, detail="Post not found")

    post = result.data
    profile = post.pop("profiles", {}) or {}
    post["author_username"] = profile.get("username", "")
    post["author_avatar"] = profile.get("avatar_url", "")
    post["user_vote"] = 0

    return post


@router.post("", status_code=status.HTTP_201_CREATED)
def create_post(post: PostCreate, user: dict = Depends(get_current_user)):
    """Create a new post (auth required)."""
    data = {
        "author_id": user["id"],
        "title": post.title,
        "body": post.body or "",
        "image_url": post.image_url or "",
        "flair": post.flair or "Discussion",
    }

    result = supabase.table("posts").insert(data).execute()

    if not result.data:
        raise HTTPException(status_code=500, detail="Failed to create post")

    return result.data[0]


@router.delete("/{post_id}")
def delete_post(post_id: str, user: dict = Depends(get_current_user)):
    """Delete own post (auth required)."""
    # Verify ownership
    existing = supabase.table("posts").select("author_id").eq("id", post_id).single().execute()
    if not existing.data:
        raise HTTPException(status_code=404, detail="Post not found")
    if existing.data["author_id"] != user["id"]:
        raise HTTPException(status_code=403, detail="Not authorized to delete this post")

    supabase.table("posts").delete().eq("id", post_id).execute()
    return {"message": "Post deleted"}


@router.post("/{post_id}/vote")
def vote_post(post_id: str, vote: VoteCreate, user: dict = Depends(get_current_user)):
    """Upvote or downvote a post. Sending the same value again removes the vote."""
    if vote.value not in (-1, 1):
        raise HTTPException(status_code=400, detail="Vote value must be 1 or -1")

    # Check existing vote
    existing = (
        supabase.table("votes")
        .select("*")
        .eq("post_id", post_id)
        .eq("user_id", user["id"])
        .execute()
    )

    old_value = 0
    if existing.data:
        old_value = existing.data[0]["value"]
        if old_value == vote.value:
            # Same vote = remove it
            supabase.table("votes").delete().eq("id", existing.data[0]["id"]).execute()
            delta = -old_value
        else:
            # Change vote direction
            supabase.table("votes").update({"value": vote.value}).eq("id", existing.data[0]["id"]).execute()
            delta = vote.value - old_value
    else:
        # New vote
        supabase.table("votes").insert({
            "post_id": post_id,
            "user_id": user["id"],
            "value": vote.value,
        }).execute()
        delta = vote.value

    # Update post vote_count
    post = supabase.table("posts").select("vote_count").eq("id", post_id).single().execute()
    new_count = (post.data["vote_count"] or 0) + delta
    supabase.table("posts").update({"vote_count": new_count}).eq("id", post_id).execute()

    # Determine current user vote state
    current_vote = 0
    if existing.data and old_value == vote.value:
        current_vote = 0  # Vote was removed
    else:
        current_vote = vote.value

    return {"vote_count": new_count, "user_vote": current_vote}
