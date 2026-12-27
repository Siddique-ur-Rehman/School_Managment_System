from datetime import date

import pytest

from app.core.paths import get_paths
from app.database.connection import create_db_engine, session_scope
from app.database.models import Student
from app.database.upgrade import upgrade_database
from app.services.dashboard_service import get_summary


@pytest.fixture
def engine(tmp_path, monkeypatch):
    monkeypatch.setenv("SCHOOL_DATA_DIR", str(tmp_path))
    paths = get_paths()
    paths.ensure()
    upgrade_database(paths)
    engine = create_db_engine(paths.database_file)
    yield engine
    engine.dispose()


def test_summary_counts_students(engine):
    with session_scope(engine) as session:
        for number, status in (("STU-0001", "active"), ("STU-0002", "withdrawn")):
            session.add(Student(admission_no=number, name="Test", gender="Male", status=status,
                                date_of_birth=date(2016, 1, 1), admission_date=date(2026, 4, 1)))
    summary = get_summary(engine)
    assert summary["total_students"] == 2
    assert summary["active_students"] == 1
    assert summary["recent"][0][0] == "STU-0002"