from fastapi import APIRouter, Depends, HTTPException, status
from utils.supabase_client import supabase
from utils.auth import get_current_user
from models.schemas import CommentCreate

router = APIRouter(prefix="/api", tags=["Comments"])


@router.get("/posts/{post_id}/comments")
def list_comments(post_id: str):
    """Get all comments for a post."""
    result = (
        supabase.table("comments")
        .select("*, profiles!comments_author_id_fkey(username, avatar_url)")
        .eq("post_id", post_id)
        .order("created_at", desc=False)
        .execute()
    )

    comments = []
    for comment in result.data:
        profile = comment.pop("profiles", {}) or {}
        comment["author_username"] = profile.get("username", "")
        comment["author_avatar"] = profile.get("avatar_url", "")
        comments.append(comment)

    return {"comments": comments}


@router.post("/posts/{post_id}/comments", status_code=status.HTTP_201_CREATED)
def create_comment(post_id: str, comment: CommentCreate, user: dict = Depends(get_current_user)):
    """Add a comment to a post (auth required)."""
    # Verify post exists
    post = supabase.table("posts").select("id, comment_count").eq("id", post_id).single().execute()
    if not post.data:
        raise HTTPException(status_code=404, detail="Post not found")

    data = {
        "post_id": post_id,
        "author_id": user["id"],
        "body": comment.body,
    }

    result = supabase.table("comments").insert(data).execute()

    if not result.data:
        raise HTTPException(status_code=500, detail="Failed to create comment")

    # Increment comment count
    new_count = (post.data["comment_count"] or 0) + 1
    supabase.table("posts").update({"comment_count": new_count}).eq("id", post_id).execute()

    return result.data[0]


@router.delete("/comments/{comment_id}")
def delete_comment(comment_id: str, user: dict = Depends(get_current_user)):
    """Delete own comment (auth required)."""
    existing = supabase.table("comments").select("author_id, post_id").eq("id", comment_id).single().execute()
    if not existing.data:
        raise HTTPException(status_code=404, detail="Comment not found")
    if existing.data["author_id"] != user["id"]:
        raise HTTPException(status_code=403, detail="Not authorized")

    # Decrement post comment count
    post_id = existing.data["post_id"]
    post = supabase.table("posts").select("comment_count").eq("id", post_id).single().execute()
    if post.data:
        new_count = max((post.data["comment_count"] or 0) - 1, 0)
        supabase.table("posts").update({"comment_count": new_count}).eq("id", post_id).execute()

    supabase.table("comments").delete().eq("id", comment_id).execute()
    return {"message": "Comment deleted"}
