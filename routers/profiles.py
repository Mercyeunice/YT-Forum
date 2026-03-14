from fastapi import APIRouter, Depends, HTTPException
from utils.supabase_client import supabase
from utils.auth import get_current_user
from models.schemas import ProfileUpdate

router = APIRouter(prefix="/api/profiles", tags=["Profiles"])


@router.get("/{user_id}")
def get_profile(user_id: str):
    """Get a user profile by ID."""
    result = supabase.table("profiles").select("*").eq("id", user_id).single().execute()
    if not result.data:
        raise HTTPException(status_code=404, detail="Profile not found")
    return result.data


@router.get("/{user_id}/posts")
def get_user_posts(user_id: str):
    """Get all posts by a user."""
    result = (
        supabase.table("posts")
        .select("*")
        .eq("author_id", user_id)
        .order("created_at", desc=True)
        .execute()
    )
    return {"posts": result.data}


@router.put("/me")
def update_profile(profile: ProfileUpdate, user: dict = Depends(get_current_user)):
    """Update the current user's profile."""
    updates = {}
    if profile.username is not None:
        updates["username"] = profile.username
    if profile.avatar_url is not None:
        updates["avatar_url"] = profile.avatar_url
    if profile.bio is not None:
        updates["bio"] = profile.bio

    if not updates:
        raise HTTPException(status_code=400, detail="No fields to update")

    result = supabase.table("profiles").update(updates).eq("id", user["id"]).execute()
    if not result.data:
        raise HTTPException(status_code=500, detail="Failed to update profile")

    return result.data[0]
