from datetime import date, timedelta

import pytest
from sqlalchemy import text

from app.core.paths import get_paths
from app.database.connection import create_db_engine, session_scope
from app.database.models import Student
from app.database.upgrade import upgrade_database
from app.services import attendance_service as service, class_service
from app.services.dashboard_service import get_summary


def test_attendance_no_duplicates_and_audited(tmp_path, monkeypatch):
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
    today = date.today()
    service.save_day(engine, today, {1: "Present"})
    assert get_summary(engine)["today_attendance"] == "1 / 1"
    service.save_day(engine, today, {1: "Absent"})
    assert service.day_sheet(engine, 1, 1, today)[0][2] == "Absent"
    with engine.connect() as connection:
        assert connection.execute(text("SELECT count(*) FROM student_attendance")).scalar_one() == 1
        assert connection.execute(text("SELECT count(*) FROM audit_logs")).scalar_one() == 1
    with pytest.raises(ValueError):
        service.save_day(engine, today + timedelta(days=1), {1: "Present"})
    engine.dispose()