import json
import logging
import shutil
import sqlite3
import tempfile
import zipfile
from contextlib import closing
from pathlib import Path, PurePosixPath

from app.core.paths import AppPaths
from app.database.upgrade import known_revisions, upgrade_database
from app.services.backup_service import create_backup, verify_backup

FOLDERS = ("database", "uploads", "documents")


def copy_backup(paths: AppPaths, folder: Path) -> Path:
    """Make a new backup and copy it to a USB drive or other folder."""
    backup = create_backup(paths, "manual")
    target = folder / backup.name
    shutil.copy2(backup, target)
    verify_backup(target)
    return target


def check_backup(backup: Path) -> dict:
    """Raise ValueError unless the backup is complete and safe to restore."""
    try:
        verify_backup(backup)
        with zipfile.ZipFile(backup) as archive:
            manifest = json.loads(archive.read("manifest.json"))
    except (OSError, KeyError, ValueError, zipfile.BadZipFile) as error:
        raise ValueError(f"This backup is incomplete or damaged. ({error})") from None
    for name in manifest["files"]:
        parts = PurePosixPath(name).parts
        if parts[0] not in FOLDERS or ".." in parts or "\\" in name or ":" in name:
            raise ValueError("This backup contains unsafe file names.")
    if manifest["schema_revision"] not in known_revisions():
        raise ValueError("This backup is from a newer version of the application.")
    return manifest


def restore_backup(paths: AppPaths, engine, backup: Path) -> Path:
    """Replace current data. Returns the safety backup of what was replaced."""
    manifest = check_backup(backup)
    with tempfile.TemporaryDirectory(dir=paths.root) as work:
        staged, old = Path(work) / "new", Path(work) / "old"
        with zipfile.ZipFile(backup) as archive:
            for name in manifest["files"]:
                archive.extract(name, staged)
        with closing(sqlite3.connect(staged / "database/school.db")) as database:
            if database.execute("PRAGMA quick_check").fetchone()[0] != "ok":
                raise ValueError("The database inside this backup is damaged.")
        safety = create_backup(paths, "prerestore")
        engine.dispose()  # close the database before moving it
        old.mkdir()
        moved = []
        try:
            for name in FOLDERS:
                (staged / name).mkdir(exist_ok=True)
                (paths.root / name).rename(old / name)
                moved.append(name)
                (staged / name).rename(paths.root / name)
            paths.ensure()
            upgrade_database(paths)  # an older backup is brought up to date
        except Exception:
            engine.dispose()
            for name in moved:  # put the previous data back
                if (paths.root / name).exists():
                    (paths.root / name).rename(Path(work) / f"failed_{name}")
                (old / name).rename(paths.root / name)
            raise
    logging.info("Restored %s. Previous data saved in %s", backup.name, safety.name)
    return safety