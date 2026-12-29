from datetime import date

import pytest

from app.core.paths import get_paths
from app.database.connection import create_db_engine
from app.database.upgrade import upgrade_database
from app.services import salary_service as service
from app.services.teacher_service import save_teacher


def test_salary_once_per_month(tmp_path, monkeypatch):
    monkeypatch.setenv("SCHOOL_DATA_DIR", str(tmp_path))
    paths = get_paths()
    paths.ensure()
    upgrade_database(paths)
    engine = create_db_engine(paths.database_file)
    save_teacher(engine, {"name": "Sana", "phone": "", "address": "", "qualification": "",
                          "salary": "25000", "joining_date": date(2026, 4, 1),
                          "status": "active"})
    assert service.month_sheet(engine, "2026-03")[0] == []
    service.pay_salary(engine, 1, "2026-05", "25000")
    with pytest.raises(ValueError):
        service.pay_salary(engine, 1, "2026-05", "100")
    rows, keys = service.month_sheet(engine, "2026-05")
    assert rows[0][3:5] == ("Paid", 2500000)
    service.cancel_salary(engine, keys[0][1], "Wrong month")
    assert service.month_sheet(engine, "2026-05")[0][0][3] == "Not paid"
    service.pay_salary(engine, 1, "2026-05", "24000")
    engine.dispose()