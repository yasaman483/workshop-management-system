"""File storage for workshop photos."""
import uuid
from pathlib import Path

from fastapi import HTTPException
from fastapi.responses import FileResponse

from app.core.config import settings

MEDIA_TYPE = 'image/jpeg'


def photo_dir(shop_id: int) -> Path:
    """Return the storage directory path for a workshop's photos."""
    return Path(settings.MEDIA_ROOT) / 'workshops' / str(shop_id)


def save_photo(shop_id: int, data: bytes) -> str:
    """Persist cleaned JPEG bytes to disk and return the stored file path."""
    directory = photo_dir(shop_id)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f'{uuid.uuid4().hex}.jpg'
    path.write_bytes(data)
    return str(path)


def discard_photo(file_path: str) -> None:
    """Remove a stored photo file from disk if it exists."""
    Path(file_path).unlink(missing_ok=True)


def file_response(file_path: str) -> FileResponse:
    """Serve a stored JPEG photo with caching and nosniff headers, or raise 404 if missing."""
    if not Path(file_path).is_file():
        raise HTTPException(404, 'Image not found')
    return FileResponse(
        file_path,
        media_type=MEDIA_TYPE,
        headers={'X-Content-Type-Options': 'nosniff', 'Cache-Control': 'private, max-age=86400'},
    )
