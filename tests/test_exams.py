from datetime import date

import pytest

from app.core.paths import get_paths
from app.database.connection import create_db_engine, session_scope
from app.database.models import Student
from app.database.upgrade import upgrade_database
from app.services import class_service, exam_service as service, subject_service


def test_marks_validation(tmp_path, monkeypatch):
    monkeypatch.setenv("SCHOOL_DATA_DIR", str(tmp_path))
    paths = get_paths()
    paths.ensure()
    upgrade_database(paths)
    engine = create_db_engine(paths.database_file)
    with session_scope(engine) as session:
        session.add(Student(admission_no="STU-0001", name="Ali", gender="Male",
                            date_of_birth=date(2018, 1, 1), admission_date=date(2026, 4, 1)))
    class_service.add_session(engine, "2026-27")
    class_service.add_class(engine, "Class 1")
    class_service.add_section(engine, 1, "A")
    class_service.assign_student(engine, 1, 1, 1)
    subject_service.add_subject_to_class(engine, 1, "Math")
    service.create_exam(engine, 1, "Midterm", "Midterm")
    service.set_exam_subject(engine, 1, 1, "50", "17")
    for bad in ("51", "-1", "abc"):
        with pytest.raises(ValueError):
            service.save_marks(engine, 1, {1: bad})
    service.save_marks(engine, 1, {1: "37.5"})
    assert service.mark_sheet(engine, 1, 1)[0][2] == "37.5"
    with pytest.raises(ValueError):
        service.set_exam_subject(engine, 1, 1, "30", "10")
    service.save_marks(engine, 1, {1: "a"})
    assert service.mark_sheet(engine, 1, 1)[0][2] == "A"
    engine.dispose()