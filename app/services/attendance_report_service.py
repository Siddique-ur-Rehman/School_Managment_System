import calendar
from datetime import date

from sqlalchemy import select

from app.database.connection import session_scope
from app.database.models import (Enrollment, Student, StudentAttendance, Teacher,
                                 TeacherAttendance)

REPORTS = ("Monthly class sheet", "Monthly teacher sheet", "Student history")


def percentage(statuses) -> str:
    """Present and Late count as attended, out of the days that were marked."""
    if not statuses:
        return "-"
    attended = sum(s in ("Present", "Late") for s in statuses)
    return f"{attended * 100 / len(statuses):.1f}%"


def _sheet(people, records, month: date):
    """people: [(id, name)], records: [(id, day, status)]"""
    days = calendar.monthrange(month.year, month.month)[1]
    marks = {}
    for person_id, day, status in records:
        if (day.year, day.month) == (month.year, month.month):
            marks.setdefault(person_id, {})[day.day] = status
    headers = ["Name"] + [str(d) for d in range(1, days + 1)] + ["P", "A", "Lv", "Lt", "%"]
    rows = []
    for person_id, name in people:
        own = marks.get(person_id, {})
        values = list(own.values())
        letters = [{"Present": "P", "Absent": "A", "Leave": "Lv", "Late": "Lt"}.get(own.get(d), "")
                   for d in range(1, days + 1)]
        totals = [values.count(s) for s in ("Present", "Absent", "Leave", "Late")]
        rows.append((name, *letters, *totals, percentage(values)))
    return headers, rows


def build(engine, report, month: date, session_id=None, section_id=None, student_id=None):
    """Returns (title, headers, rows)."""
    with session_scope(engine) as session:
        if report == "Student history":
            if not student_id:
                raise ValueError("Choose a student.")
            student = session.get(Student, student_id)
            found = session.execute(
                select(StudentAttendance.day, StudentAttendance.status)
                .join(Enrollment, Enrollment.id == StudentAttendance.enrollment_id)
                .where(Enrollment.student_id == student_id)
                .order_by(StudentAttendance.day)).all()
            title = (f"Attendance - {student.name} ({student.admission_no}) - "
                     f"{percentage([s for _, s in found])}")
            return title, ["Date", "Status"], [(f"{d:%d-%m-%Y}", s) for d, s in found]
        if report == "Monthly teacher sheet":
            people = session.execute(select(Teacher.id, Teacher.name).order_by(Teacher.name)).all()
            records = session.execute(select(
                TeacherAttendance.teacher_id, TeacherAttendance.day, TeacherAttendance.status)).all()
        else:
            people = session.execute(
                select(Enrollment.id, Student.name)
                .join(Student, Student.id == Enrollment.student_id)
                .where(Enrollment.session_id == session_id, Enrollment.section_id == section_id)
                .order_by(Student.name)).all()
            records = session.execute(select(
                StudentAttendance.enrollment_id, StudentAttendance.day,
                StudentAttendance.status)).all()
        headers, rows = _sheet(people, records, month)
        return f"{report} - {month:%m-%Y}", headers, rows