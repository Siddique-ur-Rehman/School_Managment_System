from datetime import datetime

from sqlalchemy import select

from app.core.paths import AppPaths
from app.database.connection import session_scope
from app.database.models import Guardian, Student, StudentGuardian
from app.services.image_service import prepare_photo
from app.services.student_service import _validate

FIELDS = ("name", "gender", "date_of_birth", "admission_date", "address", "previous_school")


def update_student(engine, paths: AppPaths, student_id: int, data: dict,
                   photo=None, remove_photo=False) -> None:
    data = {k: v.strip() if isinstance(v, str) else v for k, v in data.items()}
    _validate(data)
    picture = prepare_photo(photo) if photo else None
    target = kept = None
    try:
        with session_scope(engine) as session:
            student = session.get(Student, student_id)
            for field in FIELDS:
                setattr(student, field, data[field] if data[field] != "" else None)
            link = session.scalar(select(StudentGuardian)
                                  .where(StudentGuardian.student_id == student_id))
            link.relation = data["relation"]
            guardian = session.get(Guardian, link.guardian_id)
            guardian.name, guardian.phone = data["guardian_name"], data["phone"] or None
            guardian.cnic = data.get("cnic") or None
            if picture:
                student.photo_path = f"uploads/students/{student.admission_no}.jpg"
                target = paths.root / student.photo_path
                if target.exists():  # old photos are kept, never deleted
                    kept = target.with_name(
                        f"{student.admission_no}-old-{datetime.now():%Y%m%d%H%M%S%f}.jpg")
                    target.rename(kept)
                target.write_bytes(picture)
            elif remove_photo:
                student.photo_path = None
    except Exception:
        if target:
            target.unlink(missing_ok=True)
        if kept:
            kept.rename(target)
        raise