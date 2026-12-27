from io import BytesIO
from pathlib import Path

from PIL import Image, ImageOps

MAX_BYTES = 5 * 1024 * 1024


def prepare_photo(source: Path) -> bytes:
    """Validate a photo and return it as a small upright JPEG."""
    if source.stat().st_size > MAX_BYTES:
        raise ValueError("Photo must be smaller than 5 MB.")
    try:
        with Image.open(source) as image:
            if image.format not in ("JPEG", "PNG"):
                raise ValueError("wrong format")
            picture = ImageOps.exif_transpose(image).convert("RGBA")
    except Exception:
        raise ValueError("Choose a valid JPG or PNG photo.") from None
    picture.thumbnail((600, 800))
    background = Image.new("RGB", picture.size, "white")
    background.paste(picture, mask=picture.getchannel("A"))
    output = BytesIO()
    background.save(output, "JPEG", quality=85)
    return output.getvalue()