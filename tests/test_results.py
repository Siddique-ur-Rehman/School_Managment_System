from datetime import date

import pytest

from app.core.paths import get_paths
from app.database.connection import create_db_engine, session_scope
from app.database.models import Student
from app.database.upgrade import upgrade_database
from app.services import class_service, exam_service, result_service as service, subject_service


def test_positions_grades_and_rules(tmp_path, monkeypatch):
    monkeypatch.setenv("SCHOOL_DATA_DIR", str(tmp_path))
    paths = get_paths()
    paths.ensure()
    upgrade_database(paths)
    engine = create_db_engine(paths.database_file)
    class_service.add_session(engine, "2026-27")
    class_service.add_class(engine, "Class 1")
    class_service.add_section(engine, 1, "A")
    for number, name in enumerate(("Ali", "Bilal", "Sara", "Zed"), start=1):
        with session_scope(engine) as session:
            session.add(Student(admission_no=f"STU-{number:04d}", name=name, gender="Male",
                                date_of_birth=date(2018, 1, 1), admission_date=date(2026, 4, 1)))
        class_service.assign_student(engine, number, 1, 1)
    subject_service.add_subject_to_class(engine, 1, "Math")
    exam_service.create_exam(engine, 1, "Final", "Final")
    exam_service.set_exam_subject(engine, 1, 1, "100", "33")
    exam_service.save_marks(engine, 1, {1: "90", 2: "90", 3: "20", 4: ""})
    _, _, rows = service.result_sheet(engine, 1, 1)
    top = ("90.0", "A+", "1", "Pass")
    assert [r[-4:] for r in rows] == [top, top, ("20.0", "F", "-", "Fail"),
                                      ("0.0", "-", "-", "Incomplete")]
    service.save_rules(engine, 1, "A=85, F=0")
    assert service.result_sheet(engine, 1, 1)[2][0][-3] == "A"
    assert service.subject_performance(engine, 1, 1)[2][0][1:] == ("90", "66.7", "2", "1")
    for bad in ("A=70", "A=x, F=0", "A=0, B=0"):
        with pytest.raises(ValueError):
            service.save_rules(engine, 1, bad)
    engine.dispose()