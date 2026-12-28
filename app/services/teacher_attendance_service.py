from datetime import date

from sqlalchemy import select

from app.database.connection import session_scope
from app.database.models import AuditLog, Teacher, TeacherAttendance
from app.services.attendance_service import STATUSES


def day_sheet(engine, day: date) -> list[tuple]:
    """[(teacher_id, label, saved status or None)]"""
    with session_scope(engine) as session:
        saved = dict(session.execute(
            select(TeacherAttendance.teacher_id, TeacherAttendance.status)
            .where(TeacherAttendance.day == day)).all())
        return [(t.id, f"{t.name} ({t.teacher_no})", saved.get(t.id))
                for t in session.scalars(select(Teacher).order_by(Teacher.name))
                if t.id in saved or (t.status == "active" and t.joining_date <= day)]


def save_day(engine, day: date, marks: dict[int, str]) -> None:
    if day > date.today():
        raise ValueError("Attendance cannot be marked for a future date.")
    if not marks or any(status not in STATUSES for status in marks.values()):
        raise ValueError("There is nothing valid to save.")
    with session_scope(engine) as session:
        for teacher_id, status in marks.items():
            row = session.scalar(select(TeacherAttendance).where(
                TeacherAttendance.teacher_id == teacher_id, TeacherAttendance.day == day))
            if row is None:
                session.add(TeacherAttendance(teacher_id=teacher_id, day=day, status=status))
            elif row.status != status:
                session.add(AuditLog(action="teacher attendance edited", details=(
                    f"teacher {teacher_id}, {day}: {row.status} -> {status}")))
                row.status = status