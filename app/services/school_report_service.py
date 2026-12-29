from datetime import date

from sqlalchemy import select

from app.database.connection import session_scope
from app.database.models import (Enrollment, Guardian, SchoolClass, Section, Student,
                                 StudentAttendance, StudentGuardian, Teacher)
from app.services.fee_report_service import Money

REPORTS = ("Student registrations", "Class student list", "Teacher records",
           "Daily attendance")


def build(engine, report, start: date, end: date, session_id=None, section_id=None):
    """Returns (title, headers, rows)."""
    with session_scope(engine) as session:
        if report == "Teacher records":
            rows = [(t.teacher_no, t.name, t.phone or "-", t.qualification or "-",
                     f"{t.joining_date:%d-%m-%Y}", Money(t.salary_paisa), t.status)
                    for t in session.scalars(select(Teacher).order_by(Teacher.id))]
            return report, ["ID", "Name", "Phone", "Qualification", "Joined", "Salary",
                            "Status"], rows

        guardians = {student_id: (name, phone or "-") for student_id, name, phone in
                     session.execute(
                         select(StudentGuardian.student_id, Guardian.name, Guardian.phone)
                         .join(Guardian, Guardian.id == StudentGuardian.guardian_id))}
        if report == "Student registrations":
            if start > end:
                raise ValueError("'From' date must not be after 'To' date.")
            students = session.scalars(select(Student).where(
                Student.admission_date.between(start, end)).order_by(Student.id))
            rows = [(s.admission_no, s.name, *guardians.get(s.id, ("-", "-")),
                     f"{s.admission_date:%d-%m-%Y}", s.status) for s in students]
            title = f"{report} {start:%d-%m-%Y} to {end:%d-%m-%Y}"
            return title, ["Admission No", "Name", "Guardian", "Phone", "Admitted",
                           "Status"], rows

        if not (session_id and section_id):
            raise ValueError("Choose a session and a class.")
        section = session.get(Section, section_id)
        class_name = f"{session.get(SchoolClass, section.class_id).name} {section.name}"
        enrolled = session.execute(
            select(Enrollment.id, Student).join(Student, Student.id == Enrollment.student_id)
            .where(Enrollment.session_id == session_id, Enrollment.section_id == section_id)
            .order_by(Student.name)).all()
        if report == "Class student list":
            rows = [(s.admission_no, s.name, *guardians.get(s.id, ("-", "-")), s.status)
                    for _, s in enrolled]
            return (f"Class List - {class_name} ({len(rows)} students)",
                    ["Admission No", "Name", "Guardian", "Phone", "Status"], rows)

        marks = dict(session.execute(
            select(StudentAttendance.enrollment_id, StudentAttendance.status)
            .where(StudentAttendance.day == start)).all())
        rows = [(s.admission_no, s.name, marks[e]) for e, s in enrolled if e in marks]
        return (f"Daily Attendance - {class_name} - {start:%d-%m-%Y}",
                ["Admission No", "Name", "Status"], rows)