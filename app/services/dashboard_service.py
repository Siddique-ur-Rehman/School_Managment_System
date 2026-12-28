from sqlalchemy import func, select
from datetime import date

from app.database.connection import session_scope
from app.database.models import SchoolClass, Student,Teacher,StudentAttendance


def get_summary(engine) -> dict:
    with session_scope(engine) as session:
        count = lambda query: session.scalar(query) or 0
        recent = session.execute(
            select(Student.admission_no, Student.name, Student.admission_date)
            .order_by(Student.admission_date.desc(), Student.id.desc())
            .limit(10)
        ).all()
        return {
            "total_students": count(select(func.count(Student.id))),
            "active_students": count(select(func.count(Student.id)).where(Student.status == "active")),
            "total_classes": count(select(func.count(SchoolClass.id))),
            "total_teachers": count(select(func.count(Teacher.id)).where(Teacher.status == "active")),
                        "today_attendance": "{} / {}".format(
                count(select(func.count(StudentAttendance.id)).where(
                    StudentAttendance.day == date.today(),
                    StudentAttendance.status.in_(("Present", "Late")))),
                count(select(func.count(StudentAttendance.id)).where(
                    StudentAttendance.day == date.today()))),
            "recent": [tuple(row) for row in recent],
        }