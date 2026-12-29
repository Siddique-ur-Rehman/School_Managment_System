import logging

from sqlalchemy import or_, select

from app.database.connection import session_scope
from app.database.models import Guardian, Student, StudentGuardian

STATUSES = ("active", "withdrawn", "graduated")


def _query():
    return (select(Student, Guardian, StudentGuardian.relation)
            .join(StudentGuardian, StudentGuardian.student_id == Student.id)
            .join(Guardian, Guardian.id == StudentGuardian.guardian_id))


def _to_dict(student, guardian, relation) -> dict:
    data = {c.name: getattr(student, c.name) for c in Student.__table__.columns}
    data.update(guardian_name=guardian.name, phone=guardian.phone, cnic=guardian.cnic,relation=relation)
    return data


def search_students(engine, text: str = "", status: str | None = None) -> list[dict]:
    query = _query().order_by(Student.id)
    if text.strip():
        term = text.strip()
        query = query.where(or_(*(column.icontains(term, autoescape=True) for column in
                                  (Student.name, Student.admission_no, Guardian.name))))
    if status:
        query = query.where(Student.status == status)
    with session_scope(engine) as session:
        return [_to_dict(*row) for row in session.execute(query)]


def set_status(engine, student_id: int, status: str) -> None:
    if status not in STATUSES:
        raise ValueError("Unknown status.")
    with session_scope(engine) as session:
        student = session.get(Student, student_id)
        old, student.status = student.status, status
    logging.info("Student %s status changed from %s to %s", student_id, old, status)