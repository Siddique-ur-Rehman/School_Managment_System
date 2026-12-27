from datetime import datetime
from pathlib import Path

from PIL import Image

from app.core.paths import AppPaths
from app.database.connection import session_scope
from app.database.models import SchoolSettings

LOGO = "uploads/school/school_logo.png"


def get_school(engine) -> dict:
    with session_scope(engine) as session:
        row = session.get(SchoolSettings, 1)
        return {key: getattr(row, key) if row else "" for key in ("name", "address", "phone")}


def save_school(engine, name: str, address: str, phone: str) -> None:
    if not name.strip():
        raise ValueError("Enter the school name.")
    with session_scope(engine) as session:
        session.merge(SchoolSettings(id=1, name=name.strip(), address=address.strip(),
                                     phone=phone.strip()))


def save_logo(paths: AppPaths, source: Path) -> None:
    if source.stat().st_size > 5 * 1024 * 1024:
        raise ValueError("Logo must be smaller than 5 MB.")
    try:
        with Image.open(source) as image:
            logo = image.convert("RGBA")
    except Exception:
        raise ValueError("Choose a valid JPG or PNG image.") from None
    logo.thumbnail((400, 400))
    target = paths.root / LOGO
    if target.exists():  # keep the old logo
        target.rename(target.with_name(f"school_logo-old-{datetime.now():%Y%m%d%H%M%S%f}.png"))
    logo.save(target, "PNG")