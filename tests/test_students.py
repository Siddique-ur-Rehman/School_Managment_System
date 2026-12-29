from datetime import date

import pytest
from PIL import Image

from app.core.paths import get_paths
from app.services.report_service import admission_form
from app.services.student_update import update_student
from app.database.connection import create_db_engine
from app.database.upgrade import upgrade_database
from app.services.student_query import search_students, set_status
from app.services.student_service import admit_student

DATA = {"name": "Ali Khan", "guardian_name": "Ahmed Khan", "relation": "Father",
        "gender": "Male", "phone": "0300-1234567", "address": "", "previous_school": "",
        "date_of_birth": date(2018, 1, 1), "admission_date": date(2026, 4, 1)}


@pytest.fixture
def setup(tmp_path, monkeypatch):
    monkeypatch.setenv("SCHOOL_DATA_DIR", str(tmp_path))
    paths = get_paths()
    paths.ensure()
    upgrade_database(paths)
    engine = create_db_engine(paths.database_file)
    yield engine, paths
    engine.dispose()


def test_admission_saves_resized_photo(setup, tmp_path):
    engine, paths = setup
    source = tmp_path / "large.png"
    Image.new("RGB", (2000, 3000), "blue").save(source)
    assert admit_student(engine, paths, DATA, source) == "STU-0001"
    with Image.open(paths.root / "uploads/students/STU-0001.jpg") as saved:
        assert saved.height <= 800 and saved.format == "JPEG"
    assert admit_student(engine, paths, DATA) == "STU-0002"


def test_bad_photo_saves_nothing(setup, tmp_path):
    engine, paths = setup
    bad = tmp_path / "bad.jpg"
    bad.write_text("not an image")
    with pytest.raises(ValueError):
        admit_student(engine, paths, DATA, bad)
    assert admit_student(engine, paths, DATA) == "STU-0001"

def test_search_and_status(setup):
    engine, paths = setup
    admit_student(engine, paths, DATA)
    admit_student(engine, paths, {**DATA, "name": "Sara", "guardian_name": "Bilal"})
    assert [s["name"] for s in search_students(engine, "sara")] == ["Sara"]
    assert search_students(engine, "%") == []
    set_status(engine, 1, "withdrawn")
    assert [s["name"] for s in search_students(engine, status="active")] == ["Sara"]

def test_edit_keeps_old_photo_and_makes_pdf(setup, tmp_path):
    engine, paths = setup
    source = tmp_path / "a.png"
    Image.new("RGB", (100, 100), "blue").save(source)
    admit_student(engine, paths, DATA, source)
    update_student(engine, paths, 1, {**DATA, "name": "Ali Raza"}, source)
    student = search_students(engine)[0]
    assert student["name"] == "Ali Raza"
    assert len(list((paths.root / "uploads/students").glob("*.jpg"))) == 2
    assert admission_form(paths, student).read_bytes().startswith(b"%PDF")

def test_cnic_is_formatted_and_checked(setup):
    engine, paths = setup
    with pytest.raises(ValueError):
        admit_student(engine, paths, {**DATA, "cnic": "123"})
    admit_student(engine, paths, {**DATA, "cnic": "1730112345671"})
    assert search_students(engine)[0]["cnic"] == "17301-1234567-1"