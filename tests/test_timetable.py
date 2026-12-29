from datetime import date, time

import pytest

from app.core.paths import get_paths
from app.database.connection import create_db_engine
from app.database.upgrade import upgrade_database
from app.services import (class_service, export_service, subject_service,
                          timetable_service as service)
from app.services.teacher_service import save_teacher


def test_periods_clashes_and_grid(tmp_path, monkeypatch):
    monkeypatch.setenv("SCHOOL_DATA_DIR", str(tmp_path))
    paths = get_paths()
    paths.ensure()
    upgrade_database(paths)
    engine = create_db_engine(paths.database_file)
    class_service.add_session(engine, "2026-27")
    class_service.add_class(engine, "Class 1")
    class_service.add_section(engine, 1, "A")
    class_service.add_section(engine, 1, "B")
    subject_service.add_subject_to_class(engine, 1, "Math")
    save_teacher(engine, {"name": "Sana", "phone": "", "address": "", "qualification": "",
                          "salary": "0", "joining_date": date(2026, 4, 1), "status": "active"})
    subject_service.assign_teacher(engine, 1, 1, 1, 1)
    eight, nine = time(8), time(9)
    service.add_period(engine, 1, 1, [1], eight, nine, 1)
    for section, days in ((1, [0, 1]), (2, [0, 1])):  # Tuesday clashes
        teacher = service.ASSIGNED if section == 1 else 1
        with pytest.raises(ValueError):
            service.add_period(engine, 1, section, days, eight, nine, 1, teacher)
    title, headers, rows, ids = service.grid(engine, 1, section_id=1)
    assert rows == [("08:00 - 09:00", "", "Math\nSana", "", "", "", "")]  # nothing half saved
    assert service.grid(engine, 1, teacher_id=1)[2][0][2] == "Math\nClass 1 A"
    assert export_service.to_pdf(paths, {}, title, headers, rows).read_bytes().startswith(b"%PDF")
    service.remove_period(engine, ids[0][2])
    assert service.grid(engine, 1, section_id=1)[2] == []
    engine.dispose()