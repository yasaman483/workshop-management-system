"""Workshop image endpoints, including file cleanup and cover selection."""

from fastapi import APIRouter, File, HTTPException, Response, UploadFile
from sqlalchemy import func, select

from app.core.config import settings

from .dependencies import DB, Owned
from .models import WorkshopImage
from .photos import clean_photo
from .schemas import ImageInfo, WorkshopOut
from .storage import discard_photo, file_response, save_photo

router = APIRouter()


def _get_photo(db: DB, shop_id: int, image_id: int) -> WorkshopImage:
    photo = db.scalar(
        select(WorkshopImage).where(WorkshopImage.shop_id == shop_id, WorkshopImage.id == image_id)
    )
    if photo is None:
        raise HTTPException(404, "Image not found")
    return photo


@router.post('/{workshop_id}/images', response_model=ImageInfo, status_code=201)
def upload_photo(shop: Owned, db: DB, file: UploadFile = File(...)):
    """Upload, sanitize, and attach a new photo to an owned workshop."""
    count = db.scalar(select(func.count(WorkshopImage.id)).where(WorkshopImage.shop_id == shop.id))
    if count >= settings.MAX_WORKSHOP_IMAGES:
        raise HTTPException(409, f'At most {settings.MAX_WORKSHOP_IMAGES} photos per workshop')
    max_sort = db.scalar(
        select(func.max(WorkshopImage.sort_order)).where(WorkshopImage.shop_id == shop.id)
    )
    has_cover = (
        db.scalar(
            select(WorkshopImage.id)
            .where(WorkshopImage.shop_id == shop.id, WorkshopImage.is_cover.is_(True))
            .limit(1)
        )
        is not None
    )
    file_path = save_photo(shop.id, clean_photo(file))
    photo = WorkshopImage(
        shop_id=shop.id,
        file_path=file_path,
        is_cover=not has_cover,
        sort_order=0 if max_sort is None else max_sort + 1,
    )
    db.add(photo)
    try:
        db.commit()
    except Exception:
        db.rollback()
        discard_photo(file_path)
        raise
    db.expire(shop, ['images'])
    return photo


@router.get(
    '/{workshop_id}/images/{image_id}/content',
    responses={200: {'content': {'image/jpeg': {}}}},
    response_class=Response,
)
def read_photo(workshop_id: int, image_id: int, db: DB):
    """Stream the JPEG binary content of a workshop photo."""
    path = db.scalar(
        select(WorkshopImage.file_path).where(
            WorkshopImage.shop_id == workshop_id, WorkshopImage.id == image_id
        )
    )
    if path is None:
        raise HTTPException(404, 'Image not found')
    return file_response(path)


@router.put('/{workshop_id}/images/{image_id}/cover', response_model=WorkshopOut)
def set_cover(image_id: int, shop: Owned, db: DB):
    """Set the specified photo as the cover image of an owned workshop."""
    target = _get_photo(db, shop.id, image_id)
    for photo in shop.images:
        if photo.is_cover and photo.id != image_id:
            photo.is_cover = False
    db.flush()
    target.is_cover = True
    db.commit()
    return shop


@router.delete('/{workshop_id}/images/{image_id}', status_code=204, response_class=Response)
def delete_photo(image_id: int, shop: Owned, db: DB):
    """Delete a workshop photo and promote the next photo to cover if needed."""
    photo = _get_photo(db, shop.id, image_id)
    was_cover, path = photo.is_cover, photo.file_path
    db.delete(photo)
    db.flush()
    if was_cover:
        first = db.scalar(
            select(WorkshopImage)
            .where(WorkshopImage.shop_id == shop.id)
            .order_by(WorkshopImage.sort_order, WorkshopImage.id)
            .limit(1)
        )
        if first is not None:
            first.is_cover = True
    db.commit()
    discard_photo(path)
    db.expire(shop, ['images'])
    return Response(status_code=204)
