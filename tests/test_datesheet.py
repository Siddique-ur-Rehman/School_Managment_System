from datetime import date, time

import pytest

from app.core.paths import get_paths
from app.database.connection import create_db_engine
from app.database.upgrade import upgrade_database
from app.services import (class_service, datesheet_service as service, exam_service,
                          subject_service)


def test_clash_and_pdf(tmp_path, monkeypatch):
    monkeypatch.setenv("SCHOOL_DATA_DIR", str(tmp_path))
    paths = get_paths()
    paths.ensure()
    upgrade_database(paths)
    engine = create_db_engine(paths.database_file)
    class_service.add_session(engine, "2026-27")
    class_service.add_class(engine, "Class 1")
    exam_service.create_exam(engine, 1, "Final", "Final")
    for number, name in enumerate(("Math", "English"), start=1):
        subject_service.add_subject_to_class(engine, 1, name)
        exam_service.set_exam_subject(engine, 1, number, "100", "33")
    day = date(2027, 3, 1)
    service.schedule(engine, 1, day, time(9), time(11))
    with pytest.raises(ValueError):
        service.schedule(engine, 2, day, time(10), time(12))
    service.schedule(engine, 2, day, time(11), time(13))
    service.save_instructions(engine, 1, "Bring your own pen.\nBe on time.")
    assert [r[2] for r in service.date_sheet(engine, 1, 1)[2]] == ["Math", "English"]
    pdf = service.date_sheet_pdf(engine, paths, {}, 1, 1)
    assert pdf.read_bytes().startswith(b"%PDF")
    engine.dispose()