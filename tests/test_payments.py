from datetime import date

import pytest

from app.core.paths import get_paths
from app.database.connection import create_db_engine, session_scope
from app.database.models import Student
from app.database.upgrade import upgrade_database
from app.services import (class_service, fee_setup_service, invoice_service,
                          payment_service as service, receipt_service,charge_service)


def test_partial_and_duplicate_payments(tmp_path, monkeypatch):
    monkeypatch.setenv("SCHOOL_DATA_DIR", str(tmp_path))
    paths = get_paths()
    paths.ensure()
    upgrade_database(paths)
    engine = create_db_engine(paths.database_file)
    with session_scope(engine) as session:
        session.add(Student(admission_no="STU-0001", name="Ali", gender="Male",
                            date_of_birth=date(2018, 1, 1), admission_date=date(2026, 4, 1)))
    class_service.add_session(engine, "2026-27")
    class_service.add_class(engine, "Class 1")
    class_service.add_section(engine, 1, "A")
    assert invoice_service.unassigned_count(engine, 1) == 1
    class_service.assign_student(engine, 1, 1, 1)
    fee_setup_service.save_fee(engine, 1, 1, "monthly", "Tuition", "1500")
    invoice_service.generate_monthly(engine, 1, "2027-01", date(2027, 1, 10))

    first = service.pay(engine, 1, "500", "a")
    for amount, token in (("500", "a"), ("1001", "b"), ("0", "c")):
        with pytest.raises(ValueError):
            service.pay(engine, 1, amount, token)
    service.pay(engine, 1, "1000", "d")
    assert service.pending(engine, 1) == []
    data = service.receipt_data(engine, first)
    assert data["balance"] == 100000
    assert receipt_service.fee_receipt(paths, data, {}).read_bytes().startswith(b"%PDF")
    engine.dispose()

def test_charge_fine_and_cancel(tmp_path, monkeypatch):
    monkeypatch.setenv("SCHOOL_DATA_DIR", str(tmp_path))
    paths = get_paths()
    paths.ensure()
    upgrade_database(paths)
    engine = create_db_engine(paths.database_file)
    with session_scope(engine) as session:
        session.add(Student(admission_no="STU-0001", name="Ali", gender="Male",
                            date_of_birth=date(2018, 1, 1), admission_date=date(2026, 4, 1)))
    class_service.add_session(engine, "2026-27")
    class_service.add_class(engine, "Class 1")
    class_service.add_section(engine, 1, "A")
    class_service.assign_by_number(engine, "STU-0001", 1, 1)
    fee_setup_service.save_fee(engine, 1, 1, "admission", "Admission Fee", "1000")
    fee_setup_service.set_concession(engine, 1, "200", "Sibling")
    (enrollment, fee), _ = charge_service.one_off_fees(engine, 1)[0]
    charge_service.charge(engine, enrollment, fee, date(2026, 4, 10))
    with pytest.raises(ValueError):
        charge_service.charge(engine, enrollment, fee, date(2026, 4, 10))
    assert charge_service.apply_late_fine(engine, 1, "50", date(2026, 5, 1)) == 1
    assert charge_service.apply_late_fine(engine, 1, "50", date(2026, 5, 1)) == 0
    payment = service.pay(engine, 1, "850", "a")
    service.cancel_payment(engine, payment, "Wrong student")
    assert service.pending(engine, 1)[0][4] == 85000
    engine.dispose()