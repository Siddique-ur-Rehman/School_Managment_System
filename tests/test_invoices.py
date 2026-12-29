from datetime import date

from PIL import Image

from app.core.paths import get_paths
from app.database.connection import create_db_engine, session_scope
from app.database.models import Student
from app.database.upgrade import upgrade_database
from app.services import class_service, fee_setup_service, invoice_service, school_service
from app.services.report_service import admission_form


def test_invoices_and_logo(tmp_path, monkeypatch):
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
    class_service.assign_student(engine, 1, 1, 1)
    fee_setup_service.save_fee(engine, 1, 1, "monthly", "Tuition", "1500")
    fee_setup_service.set_concession(engine, 1, "200", "Sibling")
    due = date(2027, 1, 10)
    assert invoice_service.generate_monthly(engine, 1, "2027-01", due) == (1, 0)
    assert invoice_service.generate_monthly(engine, 1, "2027-01", due) == (0, 0)
    assert invoice_service.list_invoices(engine, 1, "2027-01")[0][3] == 150000

    source = tmp_path / "logo.png"
    Image.new("RGBA", (900, 900), "red").save(source)
    school_service.save_school(engine, "My School", "Peshawar", "")
    school_service.save_logo(paths, source)
    student = {key: "x" for key in ("admission_no", "name", "gender", "date_of_birth",
               "guardian_name", "relation", "phone", "address", "previous_school",
               "admission_date")} | {"photo_path": None}
    pdf = admission_form(paths, student, school_service.get_school(engine))
    assert pdf.read_bytes().startswith(b"%PDF")
    engine.dispose()