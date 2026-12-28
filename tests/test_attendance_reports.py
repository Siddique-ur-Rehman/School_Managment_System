from datetime import date

from app.core.paths import get_paths
from app.database.connection import create_db_engine
from app.database.upgrade import upgrade_database
from app.services import attendance_report_service as reports
from app.services import export_service, teacher_attendance_service
from app.services.teacher_service import save_teacher


def test_teacher_attendance_sheet(tmp_path, monkeypatch):
    monkeypatch.setenv("SCHOOL_DATA_DIR", str(tmp_path))
    paths = get_paths()
    paths.ensure()
    upgrade_database(paths)
    engine = create_db_engine(paths.database_file)
    save_teacher(engine, {"name": "Sana", "phone": "", "address": "", "qualification": "",
                          "salary": "0", "joining_date": date(2026, 4, 1), "status": "active"})
    teacher_attendance_service.save_day(engine, date(2026, 5, 4), {1: "Present"})
    teacher_attendance_service.save_day(engine, date(2026, 5, 5), {1: "Absent"})
    teacher_attendance_service.save_day(engine, date(2026, 5, 5), {1: "Late"})
    title, headers, rows = reports.build(engine, "Monthly teacher sheet", date(2026, 5, 1))
    assert len(headers) == 37 and rows[0][4:6] == ("P", "Lt")
    assert rows[0][-1] == "100.0%"
    assert export_service.to_pdf(paths, {}, title, headers, rows).read_bytes().startswith(b"%PDF")
    engine.dispose()