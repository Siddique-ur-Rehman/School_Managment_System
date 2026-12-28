from datetime import date

from sqlalchemy import select

from app.database.connection import session_scope
from app.database.models import AuditLog, Enrollment, Student, StudentAttendance

STATUSES = ("Present", "Absent", "Leave", "Late")


def day_sheet(engine, session_id, section_id, day: date) -> list[tuple]:
    """[(enrollment_id, student label, saved status or None)]"""
    with session_scope(engine) as session:
        saved = dict(session.execute(
            select(StudentAttendance.enrollment_id, StudentAttendance.status)
            .where(StudentAttendance.day == day)).all())
        query = (select(Enrollment.id, Student)
                 .join(Student, Student.id == Enrollment.student_id)
                 .where(Enrollment.session_id == session_id,
                        Enrollment.section_id == section_id)
                 .order_by(Student.name))
        return [(enrollment_id, f"{s.name} ({s.admission_no})", saved.get(enrollment_id))
                for enrollment_id, s in session.execute(query)
                if enrollment_id in saved
                or (s.status == "active" and s.admission_date <= day)]


def save_day(engine, day: date, marks: dict[int, str]) -> None:
    """Insert or correct one day. Every correction is written to the audit log."""
    if day > date.today():
        raise ValueError("Attendance cannot be marked for a future date.")
    if not marks or any(status not in STATUSES for status in marks.values()):
        raise ValueError("There is nothing valid to save.")
    with session_scope(engine) as session:
        for enrollment_id, status in marks.items():
            row = session.scalar(select(StudentAttendance).where(
                StudentAttendance.enrollment_id == enrollment_id,
                StudentAttendance.day == day))
            if row is None:
                session.add(StudentAttendance(enrollment_id=enrollment_id, day=day,
                                              status=status))
            elif row.status != status:
                session.add(AuditLog(action="attendance edited", details=(
                    f"enrollment {enrollment_id}, {day}: {row.status} -> {status}")))
                row.status = status