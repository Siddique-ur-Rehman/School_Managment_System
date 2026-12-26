import hashlib
import json
import sqlite3
import tempfile
import zipfile
from contextlib import closing
from datetime import datetime
from pathlib import Path

from app.core.paths import AppPaths
from app.core.version import APP_VERSION

DAILY_TO_KEEP = 30


def create_backup(paths: AppPaths, kind: str = "manual") -> Path:
    """Zip a consistent database copy, uploads and documents."""
    now = datetime.now()
    target = paths.root / "backups" / f"School_Backup_{kind}_{now:%Y-%m-%d_%H-%M-%S-%f}.zip"
    partial = target.with_suffix(".tmp")
    with tempfile.TemporaryDirectory() as folder:
        snapshot = Path(folder) / "school.db"
        revision = _copy_database(paths.database_file, snapshot)
        files = {"database/school.db": snapshot}
        for top in ("uploads", "documents"):
            for file in (paths.root / top).rglob("*"):
                if file.is_file():
                    files[file.relative_to(paths.root).as_posix()] = file
        manifest = {"created": now.isoformat(), "app_version": APP_VERSION,
                    "schema_revision": revision, "files": {}}
        with zipfile.ZipFile(partial, "w", zipfile.ZIP_DEFLATED) as archive:
            for name, file in files.items():
                data = file.read_bytes()
                manifest["files"][name] = hashlib.sha256(data).hexdigest()
                archive.writestr(name, data)
            archive.writestr("manifest.json", json.dumps(manifest, indent=2))
    verify_backup(partial)
    partial.replace(target)  # only complete backups get the .zip name
    return target


def _copy_database(source: Path, destination: Path) -> str | None:
    with closing(sqlite3.connect(source)) as live, closing(sqlite3.connect(destination)) as copy:
        live.backup(copy)
        if copy.execute("PRAGMA quick_check").fetchone()[0] != "ok":
            raise RuntimeError("Database is damaged; backup not created.")
        try:
            row = copy.execute("SELECT version_num FROM alembic_version").fetchone()
        except sqlite3.OperationalError:
            return None
        return row[0] if row else None


def verify_backup(backup: Path) -> None:
    """Raise if a backup is incomplete or altered."""
    with zipfile.ZipFile(backup) as archive:
        manifest = json.loads(archive.read("manifest.json"))
        if "database/school.db" not in manifest["files"]:
            raise ValueError("Backup has no database.")
        for name, expected in manifest["files"].items():
            if hashlib.sha256(archive.read(name)).hexdigest() != expected:
                raise ValueError(f"Backup file is damaged: {name}")


def daily_backup(paths: AppPaths) -> None:
    folder = paths.root / "backups"
    if not list(folder.glob(f"School_Backup_daily_{datetime.now():%Y-%m-%d}_*.zip")):
        create_backup(paths, "daily")
    for old in sorted(folder.glob("School_Backup_daily_*.zip"))[:-DAILY_TO_KEEP]:
        old.unlink()