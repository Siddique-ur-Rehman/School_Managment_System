from datetime import date

import pytest

from app.core.paths import get_paths
from app.database.connection import create_db_engine
from app.database.upgrade import upgrade_database
from app.services import class_service, subject_service
from app.services.dashboard_service import get_summary
from app.services.teacher_service import save_teacher


@pytest.fixture
def engine(tmp_path, monkeypatch):
    monkeypatch.setenv("SCHOOL_DATA_DIR", str(tmp_path))
    paths = get_paths()
    paths.ensure()
    upgrade_database(paths)
    engine = create_db_engine(paths.database_file)
    yield engine
    engine.dispose()


def test_assignments_are_per_session(engine):
    for name in ("Sana", "Bilal"):
        save_teacher(engine, {"name": name, "phone": "", "address": "", "qualification": "",
                              "salary": "0", "joining_date": date(2026, 4, 1), "status": "active"})
    class_service.add_session(engine, "2026-27")
    class_service.add_session(engine, "2027-28")
    class_service.add_class(engine, "Class 1")
    class_service.add_section(engine, 1, "A")
    subject_service.add_subject_to_class(engine, 1, "Math")
    with pytest.raises(ValueError):
        subject_service.add_subject_to_class(engine, 1, "math")
    subject_service.assign_teacher(engine, 1, 1, None, 1)
    subject_service.assign_teacher(engine, 1, 1, None, 2)  # replaces, no duplicate
    subject_service.assign_teacher(engine, 1, 1, 1, 1)
    assert [r[2] for r in subject_service.section_assignments(engine, 1, 1)] == ["Bilal", "Sana"]
    assert [r[2] for r in subject_service.section_assignments(engine, 2, 1)] == ["-", "-"]
    assert get_summary(engine)["total_teachers"] == 2