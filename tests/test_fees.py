from datetime import date

import pytest

from app.core.paths import get_paths
from app.database.connection import create_db_engine, session_scope
from app.database.models import Student
from app.database.upgrade import upgrade_database
from app.services import class_service, fee_setup_service as service
from app.utils.money import rupees


@pytest.fixture
def engine(tmp_path, monkeypatch):
    monkeypatch.setenv("SCHOOL_DATA_DIR", str(tmp_path))
    paths = get_paths()
    paths.ensure()
    upgrade_database(paths)
    engine = create_db_engine(paths.database_file)
    yield engine
    engine.dispose()


def test_fees_and_concessions(engine):
    class_service.add_session(engine, "2026-27")
    class_service.add_class(engine, "Class 1")
    service.save_fee(engine, 1, 1, "monthly", "tuition", "1,500")
    service.save_fee(engine, 1, 1, "monthly", "Tuition", "1600.50")
    assert service.list_fees(engine, 1, 1) == [("Tuition", "monthly", 160050)]
    with pytest.raises(ValueError):
        service.save_fee(engine, 1, 1, "monthly", "Books", "0")
    with session_scope(engine) as session:
        session.add(Student(admission_no="STU-0001", name="Ali", gender="Male",
                            date_of_birth=date(2018, 1, 1), admission_date=date(2026, 4, 1)))
    service.set_concession(engine, 1, "200", "Sibling")
    assert service.list_concessions(engine) == [("Ali (STU-0001)", 20000, "Sibling")]
    service.set_concession(engine, 1, "0", "Ended")
    assert service.list_concessions(engine) == []
    assert rupees(160050) == "Rs 1,600.50"