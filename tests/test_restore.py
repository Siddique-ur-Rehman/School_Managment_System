import shutil

import pytest

from app.core.paths import get_paths
from app.database.connection import create_db_engine
from app.database.upgrade import upgrade_database
from app.services import class_service, restore_service as service
from app.services.backup_service import create_backup


def test_restore_brings_back_data_and_photos(tmp_path, monkeypatch):
    monkeypatch.setenv("SCHOOL_DATA_DIR", str(tmp_path / "data"))
    paths = get_paths()
    paths.ensure()
    upgrade_database(paths)
    engine = create_db_engine(paths.database_file)
    photo = paths.root / "uploads/students/STU-0001.jpg"
    photo.write_bytes(b"original")
    class_service.add_class(engine, "Class 1")
    (tmp_path / "usb").mkdir()
    backup = service.copy_backup(paths, tmp_path / "usb")

    photo.write_bytes(b"changed")
    class_service.add_class(engine, "Class 2")
    damaged = tmp_path / "damaged.zip"
    shutil.copy(backup, damaged)
    damaged.write_bytes(damaged.read_bytes()[:200])
    with pytest.raises(ValueError):
        service.restore_backup(paths, engine, damaged)
    assert photo.read_bytes() == b"changed"

    safety = service.restore_backup(paths, engine, backup)
    assert photo.read_bytes() == b"original"
    assert [name for _, name in class_service.classes(engine)] == ["Class 1"]
    service.restore_backup(paths, engine, safety)  # the replaced data is recoverable
    assert len(class_service.classes(engine)) == 2
    engine.dispose()


def test_older_backup_is_upgraded(tmp_path, monkeypatch):
    monkeypatch.setenv("SCHOOL_DATA_DIR", str(tmp_path))
    paths = get_paths()
    paths.ensure()
    from alembic import command
    from alembic.config import Config
    command.upgrade(Config("alembic.ini"), "0001")
    old = create_backup(paths)
    upgrade_database(paths)
    engine = create_db_engine(paths.database_file)
    service.restore_backup(paths, engine, old)
    assert class_service.classes(engine) == []
    assert class_service.sessions(engine) == []
    engine.dispose()