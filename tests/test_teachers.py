from datetime import date

import pytest

from app.core.paths import get_paths
from app.database.connection import create_db_engine
from app.database.upgrade import upgrade_database
from app.services.teacher_service import list_teachers, save_teacher, to_paisa

DATA = {"name": "Sana", "phone": "", "address": "", "qualification": "BEd",
        "salary": "25,000.50", "joining_date": date(2026, 4, 1), "status": "active"}


@pytest.fixture
def engine(tmp_path, monkeypatch):
    monkeypatch.setenv("SCHOOL_DATA_DIR", str(tmp_path))
    paths = get_paths()
    paths.ensure()
    upgrade_database(paths)
    engine = create_db_engine(paths.database_file)
    yield engine
    engine.dispose()


def test_register_and_edit(engine):
    assert save_teacher(engine, DATA) == "TCH-0001"
    assert save_teacher(engine, {**DATA, "name": "Sana Khan"}, 1) == "TCH-0001"
    teacher = list_teachers(engine)[0]
    assert teacher["name"] == "Sana Khan" and teacher["salary_paisa"] == 2500050


@pytest.mark.parametrize("bad", ["abc", "-1", "1.005", "NaN"])
def test_bad_salary(bad):
    with pytest.raises(ValueError):
        to_paisa(bad)