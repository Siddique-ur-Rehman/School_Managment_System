from datetime import date

import pytest
from PIL import Image

from app.core.paths import get_paths
from app.database.connection import create_db_engine
from app.database.upgrade import upgrade_database
from app.services import class_service, dmc_service as service, exam_service, subject_service
from app.services.student_service import admit_student


def test_dmc_with_photo_and_history(tmp_path, monkeypatch):
    monkeypatch.setenv("SCHOOL_DATA_DIR", str(tmp_path))
    paths = get_paths()
    paths.ensure()
    upgrade_database(paths)
    engine = create_db_engine(paths.database_file)
    photo = tmp_path / "p.png"
    Image.new("RGB", (100, 120), "blue").save(photo)
    admit_student(engine, paths, {
        "name": "Ali", "guardian_name": "Ahmed", "relation": "Father", "gender": "Male",
        "phone": "", "address": "", "previous_school": "",
        "date_of_birth": date(2018, 1, 1), "admission_date": date(2026, 4, 1)}, photo)
    class_service.add_session(engine, "2026-27")
    class_service.add_class(engine, "Class 1")
    class_service.add_section(engine, 1, "A")
    class_service.assign_student(engine, 1, 1, 1)
    subject_service.add_subject_to_class(engine, 1, "Math")
    exam_service.create_exam(engine, 1, "Final", "Final")
    exam_service.set_exam_subject(engine, 1, 1, "100", "33")
    with pytest.raises(ValueError):
        service.dmc_pdf(paths, {}, service.cards(engine, 1, 1))
    exam_service.save_marks(engine, 1, {1: "75"})
    service.save_remark(engine, 1, 1, "Good work")
    card = service.cards(engine, 1, 1)[0]
    assert (card["guardian"], card["remark"], card["grade"]) == ("Ahmed", "Good work", "A")
    assert service.history(engine, 1) == [("2026-27", "Final", "75.0", "A", "Pass")]
    assert service.dmc_pdf(paths, {}, [card]).read_bytes().startswith(b"%PDF")
    engine.dispose()