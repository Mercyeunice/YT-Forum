import uuid
from fastapi import APIRouter, Depends, HTTPException, UploadFile, File
from utils.supabase_client import supabase
from utils.auth import get_current_user

router = APIRouter(prefix="/api", tags=["Upload"])

ALLOWED_TYPES = {"image/jpeg", "image/png", "image/gif", "image/webp"}
MAX_SIZE = 5 * 1024 * 1024  # 5MB


@router.post("/upload")
async def upload_image(
    file: UploadFile = File(...),
    user: dict = Depends(get_current_user),
):
    """Upload an image to Supabase Storage and return the public URL."""
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(status_code=400, detail="Only JPEG, PNG, GIF, and WebP images are allowed")

    contents = await file.read()
    if len(contents) > MAX_SIZE:
        raise HTTPException(status_code=400, detail="File size exceeds 5MB limit")

    # Create a unique filename under the user's folder
    ext = file.filename.rsplit(".", 1)[-1] if "." in file.filename else "jpg"
    filename = f"{user['id']}/{uuid.uuid4().hex}.{ext}"

    result = supabase.storage.from_("post-images").upload(
        filename,
        contents,
        file_options={"content-type": file.content_type},
    )

    # Build the public URL
    public_url = f"{supabase.supabase_url}/storage/v1/object/public/post-images/{filename}"

    return {"url": public_url}
