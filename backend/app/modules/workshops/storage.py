"""File storage for workshop photos."""
import uuid
from pathlib import Path

from fastapi import HTTPException
from fastapi.responses import FileResponse

from app.core.config import settings

MEDIA_TYPE = 'image/jpeg'


def photo_dir(shop_id: int) -> Path:
    return Path(settings.MEDIA_ROOT) / 'workshops' / str(shop_id)


def save_photo(shop_id: int, data: bytes) -> str:
    directory = photo_dir(shop_id)
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / f'{uuid.uuid4().hex}.jpg'
    path.write_bytes(data)
    return str(path)


def discard_photo(file_path: str) -> None:
    Path(file_path).unlink(missing_ok=True)


def file_response(file_path: str) -> FileResponse:
    if not Path(file_path).is_file():
        raise HTTPException(404, 'Image not found')
    return FileResponse(
        file_path,
        media_type=MEDIA_TYPE,
        headers={'X-Content-Type-Options': 'nosniff', 'Cache-Control': 'private, max-age=86400'},
    )
