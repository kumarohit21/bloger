"""Upload route (image file upload to local or S3)."""

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from dependencies import require_role
from models.user import User
from schemas.schemas import UploadOut
from storage import create_storage

router = APIRouter(prefix="/api/uploads", tags=["uploads"])

_editor_dep = require_role("editor")

_storage = None


def _get_storage():
    global _storage
    if _storage is None:
        _storage = create_storage()
    return _storage


@router.post("", response_model=UploadOut)
async def upload_image(
    image: UploadFile = File(...),
    _user: User = Depends(_editor_dep),
):
    if not image.content_type or not image.content_type.startswith("image/"):
        raise HTTPException(400, "Only image uploads are allowed.")

    data = await image.read()
    if len(data) > 5 * 1024 * 1024:
        raise HTTPException(400, "Image must be under 5 MB.")

    storage = _get_storage()
    try:
        url = await storage.upload(data, image.filename or "image.jpg", image.content_type)
    except Exception:
        raise HTTPException(500, "Upload failed.")

    return UploadOut(url=url, storage=storage.type)
