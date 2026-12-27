from datetime import date

import pytest

from app.core.paths import get_paths
from app.database.connection import create_db_engine, session_scope
from app.database.models import Student
from app.database.upgrade import upgrade_database
from app.services import class_service as service


@pytest.fixture
def engine(tmp_path, monkeypatch):
    monkeypatch.setenv("SCHOOL_DATA_DIR", str(tmp_path))
    paths = get_paths()
    paths.ensure()
    upgrade_database(paths)
    engine = create_db_engine(paths.database_file)
    yield engine
    engine.dispose()


def test_enrollment_history_is_kept(engine):
    with session_scope(engine) as session:
        session.add(Student(admission_no="STU-0001", name="Ali", gender="Male",
                            date_of_birth=date(2018, 1, 1), admission_date=date(2026, 4, 1)))
    service.add_session(engine, "2026-27")
    service.add_session(engine, "2027-28")
    service.add_class(engine, "Class 1")
    service.add_section(engine, 1, "a")
    service.add_section(engine, 1, "b")
    with pytest.raises(ValueError):
        service.add_class(engine, "class 1")
    service.assign_student(engine, 1, 1, 1)
    service.assign_student(engine, 1, 2, 2)
    assert len(service.class_list(engine, 1, 1)) == 1
    assert len(service.class_list(engine, 2, 2)) == 1
    service.assign_student(engine, 1, 2, 1)  # correction inside one session
    assert service.class_list(engine, 2, 2) == []
    assert len(service.class_list(engine, 1, 1)) == 1