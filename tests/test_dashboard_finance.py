from datetime import date

from app.core.paths import get_paths
from app.database.connection import create_db_engine
from app.database.upgrade import upgrade_database
from app.services.dashboard_finance_service import finance_summary


def test_empty_finance_summary(tmp_path, monkeypatch):
    monkeypatch.setenv("SCHOOL_DATA_DIR", str(tmp_path))
    paths = get_paths()
    paths.ensure()
    upgrade_database(paths)
    engine = create_db_engine(paths.database_file)
    data = finance_summary(engine, date(2027, 2, 15))
    assert [m for m, _ in data["months"]] == [
        "2026-09", "2026-10", "2026-11", "2026-12", "2027-01", "2027-02"]
    assert (data["collected"], data["pending"], data["upcoming"]) == (0, 0, [])
    engine.dispose()