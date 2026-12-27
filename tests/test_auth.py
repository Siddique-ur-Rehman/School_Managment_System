import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import text

from app.core.paths import get_paths
from app.database.connection import create_db_engine
from app.services import auth_service


@pytest.fixture
def engine(tmp_path, monkeypatch):
    monkeypatch.setenv("SCHOOL_DATA_DIR", str(tmp_path))
    command.upgrade(Config("alembic.ini"), "head")
    engine = create_db_engine(get_paths().database_file)
    yield engine
    engine.dispose()


def test_setup_and_login(engine):
    auth_service.create_admin(engine, "admin", "secret-pass")
    assert auth_service.login(engine, "admin", "secret-pass")
    assert not auth_service.login(engine, "admin", "wrong")
    with pytest.raises(ValueError):
        auth_service.create_admin(engine, "second", "secret-pass")
    with engine.connect() as connection:
        stored = connection.execute(text("SELECT password_hash FROM users")).scalar_one()
    assert stored.startswith("$argon2")


def test_upgrade_keeps_existing_students(tmp_path, monkeypatch):
    monkeypatch.setenv("SCHOOL_DATA_DIR", str(tmp_path))
    command.upgrade(Config("alembic.ini"), "0001")
    engine = create_db_engine(get_paths().database_file)
    with engine.begin() as connection:
        connection.execute(text(
            "INSERT INTO students (admission_no, name, date_of_birth, gender, admission_date, status) "
            "VALUES ('STU-0001', 'Test', '2016-01-01', 'Male', '2026-04-01', 'active')"))
    command.upgrade(Config("alembic.ini"), "head")
    with engine.connect() as connection:
        assert connection.execute(text("SELECT count(*) FROM students")).scalar_one() == 1
    engine.dispose()

def test_change_password(engine):
    auth_service.create_admin(engine, "admin", "secret-pass")
    with pytest.raises(ValueError):
        auth_service.change_password(engine, "wrong", "new-secret-pass")
    auth_service.change_password(engine, "secret-pass", "new-secret-pass")
    assert auth_service.login(engine, "admin", "new-secret-pass")
    assert not auth_service.login(engine, "admin", "secret-pass")