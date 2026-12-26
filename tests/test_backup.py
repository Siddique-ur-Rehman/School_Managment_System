import zipfile

import pytest

from app.core.paths import get_paths
from app.database.upgrade import upgrade_database
from app.services.backup_service import create_backup, daily_backup, verify_backup


@pytest.fixture
def paths(tmp_path, monkeypatch):
    monkeypatch.setenv("SCHOOL_DATA_DIR", str(tmp_path))
    paths = get_paths()
    paths.ensure()
    upgrade_database(paths)
    return paths


def test_backup_contains_database_and_photo(paths):
    (paths.root / "uploads/students/STU-0001.jpg").write_bytes(b"photo")
    backup = create_backup(paths)
    verify_backup(backup)
    with zipfile.ZipFile(backup) as archive:
        assert archive.read("uploads/students/STU-0001.jpg") == b"photo"
        assert "database/school.db" in archive.namelist()


def test_daily_backup_runs_once_a_day(paths):
    daily_backup(paths)
    daily_backup(paths)
    assert len(list((paths.root / "backups").glob("*daily*.zip"))) == 1