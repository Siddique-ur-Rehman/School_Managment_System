import re
from datetime import date, datetime

from app.core.paths import AppPaths
from app.database.connection import session_scope
from app.database.models import Guardian, Student, StudentGuardian
from app.services.image_service import prepare_photo


def _validate(data: dict) -> None:
    if not data["name"]:
        raise ValueError("Enter the student's name.")
    if not data["guardian_name"]:
        raise ValueError("Enter the father's or guardian's name.")
    if data["phone"] and not re.fullmatch(r"\+?[\d\- ]{7,15}", data["phone"]):
        raise ValueError("Enter a valid phone number.")
    cnic = data.get("cnic", "").replace("-", "").replace(" ", "")
    if cnic:
        if not re.fullmatch(r"[0-9]{13}", cnic):
            raise ValueError("CNIC must have 13 digits, like 17301-1234567-1.")
        data["cnic"] = f"{cnic[:5]}-{cnic[5:12]}-{cnic[12]}"
    if data["admission_date"] > date.today():
        raise ValueError("Admission date cannot be in the future.")
    if data["date_of_birth"] >= data["admission_date"]:
        raise ValueError("Date of birth must be before the admission date.")


def admit_student(engine, paths: AppPaths, data: dict, photo=None) -> str:
    """Save student, guardian and photo together. Returns the admission number."""
    data = {k: v.strip() if isinstance(v, str) else v for k, v in data.items()}
    _validate(data)
    picture = prepare_photo(photo) if photo else None
    written = None
    try:
        with session_scope(engine) as session:
            student = Student(
                admission_no="NEW", name=data["name"], gender=data["gender"],
                date_of_birth=data["date_of_birth"], admission_date=data["admission_date"],
                address=data["address"] or None,
                previous_school=data["previous_school"] or None)
            guardian = Guardian(name=data["guardian_name"], cnic=data.get("cnic") or None,phone=data["phone"] or None)
            session.add_all([student, guardian])
            session.flush()  # gives both rows their ids
            number = student.admission_no = f"STU-{student.id:04d}"
            session.add(StudentGuardian(student_id=student.id, guardian_id=guardian.id,
                                        relation=data["relation"]))
            if picture:
                student.photo_path = f"uploads/students/{number}.jpg"
                target = paths.root / student.photo_path
                if target.exists():  # leftover from an interrupted save: keep it aside
                    target.rename(target.with_name(f"{number}-old-{datetime.now():%Y%m%d%H%M%S}.jpg"))
                written = target
                target.write_bytes(picture)
    except Exception:
        if written:
            written.unlink(missing_ok=True)
        raise
    return number