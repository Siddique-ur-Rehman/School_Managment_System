from datetime import date

from openpyxl import load_workbook

from app.core.paths import get_paths
from app.database.connection import create_db_engine, session_scope
from app.database.models import Student
from app.database.upgrade import upgrade_database
from app.services import (class_service, export_service, fee_report_service as reports,
                          fee_setup_service, invoice_service, payment_service)


def test_reports_and_exports(tmp_path, monkeypatch):
    monkeypatch.setenv("SCHOOL_DATA_DIR", str(tmp_path))
    paths = get_paths()
    paths.ensure()
    upgrade_database(paths)
    engine = create_db_engine(paths.database_file)
    with session_scope(engine) as session:
        session.add(Student(admission_no="STU-0001", name="=Ali", gender="Male",
                            date_of_birth=date(2018, 1, 1), admission_date=date(2026, 4, 1)))
    class_service.add_session(engine, "2026-27")
    class_service.add_class(engine, "Class 1")
    class_service.add_section(engine, 1, "A")
    class_service.assign_student(engine, 1, 1, 1)
    fee_setup_service.save_fee(engine, 1, 1, "monthly", "Tuition", "1500")
    invoice_service.generate_monthly(engine, 1, "2026-05", date(2026, 5, 10))
    payment_service.pay(engine, 1, "500", "a")

    today = date.today()
    assert reports.build(engine, "Daily collection", today)[2][-1][3] == 50000
    assert reports.build(engine, "Monthly collection", today)[2][-1][3] == 50000
    assert reports.build(engine, "Pending fees", today)[2][-1][4] == 100000
    assert reports.build(engine, "Student fee history", today, 1)[2][0][2:] == (150000, 50000, 100000)
    title, headers, rows = reports.build(engine, "Defaulters", today, today=date(2026, 6, 1))
    assert rows[-1][3] == 100000
    assert export_service.to_pdf(paths, {}, title, headers, rows).read_bytes().startswith(b"%PDF")
    sheet = load_workbook(export_service.to_excel(paths, {}, title, headers, rows)).active
    assert sheet["B4"].value == "=Ali" and sheet["B4"].data_type == "s"
    assert sheet["D4"].value == 1000
    engine.dispose()