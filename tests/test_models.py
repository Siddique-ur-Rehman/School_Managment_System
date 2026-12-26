from datetime import date

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy.exc import IntegrityError

from app.core.paths import get_paths
from app.database.connection import create_db_engine, session_scope
from app.database.models import Student


@pytest.fixture
def engine(tmp_path, monkeypatch):
    monkeypatch.setenv("SCHOOL_DATA_DIR", str(tmp_path))  # never touch real data
    command.upgrade(Config("alembic.ini"), "head")
    engine = create_db_engine(get_paths().database_file)
    yield engine
    engine.dispose()


def new_student():
    return Student(admission_no="STU-0001", name="Test", gender="Male",
                   date_of_birth=date(2016, 1, 1), admission_date=date(2026, 4, 1))


def test_admission_number_is_unique(engine):
    with session_scope(engine) as session:
        session.add(new_student())
    with pytest.raises(IntegrityError):
        with session_scope(engine) as session:
            session.add(new_student())


def test_migrations_match_models(engine):
    command.check(Config("alembic.ini"))