from datetime import date

import pytest

from app.core.paths import get_paths
from app.database.connection import create_db_engine, session_scope
from app.database.models import Student
from app.database.upgrade import upgrade_database
from app.services import class_service, promotion_service as service


@pytest.fixture
def engine(tmp_path, monkeypatch):
    monkeypatch.setenv("SCHOOL_DATA_DIR", str(tmp_path))
    paths = get_paths()
    paths.ensure()
    upgrade_database(paths)
    engine = create_db_engine(paths.database_file)
    yield engine
    engine.dispose()


def test_promotion_keeps_history(engine):
    with session_scope(engine) as session:
        session.add(Student(admission_no="STU-0001", name="Ali", gender="Male",
                            date_of_birth=date(2018, 1, 1), admission_date=date(2026, 4, 1)))
    class_service.add_session(engine, "2026-27")
    class_service.add_session(engine, "2027-28")
    for number, name in enumerate(("Class 1", "Class 2"), start=1):
        class_service.add_class(engine, name)
        class_service.add_section(engine, number, "A")
    class_service.assign_student(engine, 1, 1, 1)
    with pytest.raises(ValueError):
        service.promote(engine, [1], 1, 1, 2)
    assert service.promote(engine, [1], 1, 2, 2) == 1
    assert service.promote(engine, [1], 1, 2, 2) == 0
    assert service.history(engine, 1) == ["2026-27: Class 1 - A", "2027-28: Class 2 - A"]
    service.graduate(engine, [1])
    assert service.students_in(engine, 2, 2) == []