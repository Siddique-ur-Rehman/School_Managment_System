import pytest
from sqlalchemy import text

from app.core.paths import AppPaths
from app.database.connection import create_db_engine, session_scope


@pytest.fixture
def engine(tmp_path):
    paths = AppPaths(tmp_path)
    paths.ensure()
    engine = create_db_engine(paths.database_file)
    yield engine
    engine.dispose()


def test_ensure_keeps_existing_files(tmp_path):
    paths = AppPaths(tmp_path)
    paths.ensure()
    photo = tmp_path / "uploads/students/STU-0001.jpg"
    photo.write_bytes(b"photo")
    paths.ensure()
    assert photo.read_bytes() == b"photo"


def test_foreign_keys_enabled(engine):
    with engine.connect() as connection:
        assert connection.execute(text("PRAGMA foreign_keys")).scalar_one() == 1


def test_data_survives_restart_and_failures_roll_back(engine):
    with session_scope(engine) as session:
        session.execute(text("CREATE TABLE t (n INTEGER)"))
        session.execute(text("INSERT INTO t VALUES (1)"))
    with pytest.raises(RuntimeError):
        with session_scope(engine) as session:
            session.execute(text("INSERT INTO t VALUES (2)"))
            raise RuntimeError("simulated crash")
    engine.dispose()  # close all connections, like closing the app
    with engine.connect() as connection:
        assert connection.execute(text("SELECT n FROM t")).scalars().all() == [1]