"""Upload validation and image decoding shared by face and detection routes."""
import io

from fastapi import HTTPException, UploadFile
from PIL import Image, ImageOps, UnidentifiedImageError

from core.config import get_settings

ALLOWED_TYPES = {"image/jpeg", "image/png", "image/webp", "application/octet-stream"}


async def read_image(file: UploadFile, max_width: int = 1200) -> Image.Image:
    settings = get_settings()
    if file.content_type and file.content_type not in ALLOWED_TYPES:
        raise HTTPException(415, "Unsupported file type. Use JPEG, PNG or WEBP.")
    data = await file.read(settings.max_upload_mb * 1024 * 1024 + 1)
    if not data:
        raise HTTPException(400, "Uploaded file is empty.")
    if len(data) > settings.max_upload_mb * 1024 * 1024:
        raise HTTPException(413, f"Image larger than {settings.max_upload_mb} MB.")
    try:
        img = Image.open(io.BytesIO(data))
        img = ImageOps.exif_transpose(img).convert("RGB")
    except (UnidentifiedImageError, OSError):
        raise HTTPException(400, "File is not a valid image.")
    if img.width > max_width:
        img = img.resize((max_width, int(img.height * max_width / img.width)), Image.LANCZOS)
    return img
