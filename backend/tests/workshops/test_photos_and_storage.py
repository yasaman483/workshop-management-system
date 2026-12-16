from io import BytesIO
from pathlib import Path

import pytest
from fastapi import HTTPException, UploadFile
from PIL import Image

from app.core.config import settings
from app.modules.workshops.photos import MAX_BYTES, clean_photo
from app.modules.workshops.storage import discard_photo, file_response, save_photo


def _upload(data: bytes, filename: str = 'photo.png') -> UploadFile:
    return UploadFile(file=BytesIO(data), filename=filename)


def test_clean_photo_converts_png_and_webp_to_stripped_jpeg():
    for fmt in ('PNG', 'WEBP'):
        buf = BytesIO()
        img = Image.new('RGBA', (2400, 1200), (10, 20, 30, 128))
        img.save(buf, format=fmt)
        cleaned = clean_photo(_upload(buf.getvalue(), f'pic.{fmt.lower()}'))

        with Image.open(BytesIO(cleaned)) as out:
            assert out.format == 'JPEG'
            assert out.mode == 'RGB'
            assert max(out.size) == 1600
            assert out.getexif() == {}


def test_clean_photo_transposes_exif_and_strips_metadata():
    buf = BytesIO()
    img = Image.new('RGB', (40, 20), (255, 0, 0))
    exif = Image.Exif()
    exif[0x0112] = 6  # Rotate 90 CW -> should become 20x40
    exif[0x010E] = 'secret-camera-note'
    img.save(buf, format='JPEG', exif=exif)

    cleaned = clean_photo(_upload(buf.getvalue(), 'exif.jpg'))
    with Image.open(BytesIO(cleaned)) as out:
        assert out.size == (20, 40)
        assert 0x010E not in out.getexif()


def test_clean_photo_rejects_oversized_bytes():
    with pytest.raises(HTTPException) as exc:
        clean_photo(_upload(b'x' * (MAX_BYTES + 1), 'huge.jpg'))
    assert exc.value.status_code == 413


def test_clean_photo_rejects_excessive_pixels():
    buf = BytesIO()
    Image.new('RGB', (5000, 4000)).save(buf, format='PNG')  # 20 MP > 16 MP
    with pytest.raises(HTTPException) as exc:
        clean_photo(_upload(buf.getvalue(), 'huge_dims.png'))
    assert exc.value.status_code == 413


def test_clean_photo_rejects_animated_webp():
    buf = BytesIO()
    frames = [Image.new('RGB', (10, 10), 'red'), Image.new('RGB', (10, 10), 'blue')]
    frames[0].save(buf, format='WEBP', save_all=True, append_images=frames[1:])
    with pytest.raises(HTTPException) as exc:
        clean_photo(_upload(buf.getvalue(), 'anim.webp'))
    assert exc.value.status_code == 415


@pytest.mark.parametrize('payload', [b'', b'not an image'])
def test_clean_photo_rejects_invalid_bytes(payload):
    with pytest.raises(HTTPException) as exc:
        clean_photo(_upload(payload, 'bad.jpg'))
    assert exc.value.status_code == 415


def test_clean_photo_rejects_gif():
    buf = BytesIO()
    Image.new('RGB', (10, 10)).save(buf, format='GIF')
    with pytest.raises(HTTPException) as exc:
        clean_photo(_upload(buf.getvalue(), 'pic.gif'))
    assert exc.value.status_code == 415


def test_storage_save_read_and_discard(tmp_path, monkeypatch):
    monkeypatch.setattr(settings, 'MEDIA_ROOT', str(tmp_path / 'media'))
    saved = save_photo(42, b'jpeg-bytes')
    assert Path(saved).is_file()
    assert Path(saved).read_bytes() == b'jpeg-bytes'

    resp = file_response(saved)
    assert resp.media_type == 'image/jpeg'
    assert resp.headers['x-content-type-options'] == 'nosniff'

    discard_photo(saved)
    assert not Path(saved).exists()
    discard_photo(saved)  # idempotent

    with pytest.raises(HTTPException) as exc:
        file_response(saved)
    assert exc.value.status_code == 404
