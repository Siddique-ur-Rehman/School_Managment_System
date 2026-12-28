from datetime import date

import pytest

from app.core.paths import get_paths
from app.database.connection import create_db_engine, session_scope
from app.database.models import Student
from app.database.upgrade import upgrade_database
from app.services import attendance_service, class_service, monthly_service as service


def test_monthly_record_and_comparison(tmp_path, monkeypatch):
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
    attendance_service.save_day(engine, date(2026, 5, 4), {1: "Present"})
    data = {"exam_id": None, "homework": "Good", "participation": "Good",
            "behaviour": "Excellent", "comment": "Keep it up"}
    with pytest.raises(ValueError):
        service.report(engine, 1, 1, "2026-05")
    service.save_record(engine, 1, 1, "2026-05", data)
    service.save_record(engine, 1, 1, "2026-05", {**data, "homework": "Excellent"})
    service.save_record(engine, 1, 1, "2026-06", data)
    rows = service.comparison(engine, 1, 1)[2]
    assert [r[0] for r in rows] == ["2026-05", "2026-06"]
    assert rows[0][1:4] == ("100.0%", "-", "Excellent")
    assert ("Fee status", "No invoice") in service.report(engine, 1, 1, "2026-05")[2]
    engine.dispose()