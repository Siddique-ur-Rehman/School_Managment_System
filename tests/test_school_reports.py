from datetime import date

import pytest

from app.core.paths import get_paths
from app.database.connection import create_db_engine
from app.database.upgrade import upgrade_database
from app.services import (attendance_service, class_service, export_service,
                          school_report_service as reports)
from app.services.student_service import admit_student


def test_school_reports(tmp_path, monkeypatch):
    monkeypatch.setenv("SCHOOL_DATA_DIR", str(tmp_path))
    paths = get_paths()
    paths.ensure()
    upgrade_database(paths)
    engine = create_db_engine(paths.database_file)
    admit_student(engine, paths, {
        "name": "Ali", "guardian_name": "Ahmed", "relation": "Father", "gender": "Male",
        "phone": "", "address": "", "previous_school": "",
        "date_of_birth": date(2018, 1, 1), "admission_date": date(2026, 4, 1)})
    class_service.add_session(engine, "2026-27")
    class_service.add_class(engine, "Class 1")
    class_service.add_section(engine, 1, "A")
    class_service.assign_student(engine, 1, 1, 1)
    day = date(2026, 5, 4)
    attendance_service.save_day(engine, day, {1: "Leave"})

    found = reports.build(engine, "Student registrations", date(2026, 1, 1), date(2026, 12, 31))
    assert found[2][0][:3] == ("STU-0001", "Ali", "Ahmed")
    assert len(reports.build(engine, "Class student list", day, day, 1, 1)[2]) == 1
    title, headers, rows = reports.build(engine, "Daily attendance", day, day, 1, 1)
    assert rows == [("STU-0001", "Ali", "Leave")]
    assert reports.build(engine, "Teacher records", day, day)[2] == []
    assert export_service.to_pdf(paths, {}, title, headers, rows).read_bytes().startswith(b"%PDF")
    with pytest.raises(ValueError):
        reports.build(engine, "Student registrations", date(2027, 1, 1), day)
    engine.dispose()