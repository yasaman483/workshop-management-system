from io import BytesIO
from fastapi import HTTPException, UploadFile
from PIL import Image, ImageOps, UnidentifiedImageError

MAX_BYTES = 5 * 1024 * 1024
MAX_PIXELS = 16_000_000


def clean_photo(file: UploadFile) -> bytes:
    """Validate, EXIF-transpose, downscale, strip metadata, and encode an uploaded photo as JPEG."""
    raw = file.file.read(MAX_BYTES + 1)
    if len(raw) > MAX_BYTES:
        raise HTTPException(413, 'Maximum upload size is 5 MiB')
    try:
        with Image.open(BytesIO(raw), formats=['JPEG', 'PNG', 'WEBP']) as src:
            if src.width * src.height > MAX_PIXELS:
                raise HTTPException(413, 'Maximum image area is 16 megapixels')
            if getattr(src, 'n_frames', 1) != 1:
                raise HTTPException(415, 'Animated images are not supported')
            image = ImageOps.exif_transpose(src).convert('RGB')
            image.thumbnail((1600, 1600))
            image.info.clear()
            output = BytesIO()
            image.save(output, format='JPEG', quality=85)
            return output.getvalue()
    except Image.DecompressionBombError:
        raise HTTPException(413, 'Image dimensions too large') from None
    except (UnidentifiedImageError, OSError, ValueError, SyntaxError):
        raise HTTPException(415, 'Provide a valid JPEG, PNG or WebP image') from None
