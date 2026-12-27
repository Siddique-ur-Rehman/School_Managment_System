import re
from datetime import date


from sqlalchemy import select

from app.database.connection import session_scope
from app.database.models import Teacher
from app.utils.money import to_paisa


def save_teacher(engine, data: dict, teacher_id: int | None = None) -> str:
    data = {k: v.strip() if isinstance(v, str) else v for k, v in data.items()}
    if not data["name"]:
        raise ValueError("Enter the teacher's name.")
    if data["phone"] and not re.fullmatch(r"\+?[\d\- ]{7,15}", data["phone"]):
        raise ValueError("Enter a valid phone number.")
    if data["joining_date"] > date.today():
        raise ValueError("Joining date cannot be in the future.")
    salary = to_paisa(data.pop("salary"))
    with session_scope(engine) as session:
        if teacher_id:
            teacher = session.get(Teacher, teacher_id)
        else:
            teacher = Teacher(teacher_no="NEW")
        for key, value in data.items():
            setattr(teacher, key, value if value != "" else None)
        teacher.salary_paisa = salary
        session.add(teacher)
        session.flush()
        if not teacher_id:
            teacher.teacher_no = f"TCH-{teacher.id:04d}"
        return teacher.teacher_no


def list_teachers(engine) -> list[dict]:
    with session_scope(engine) as session:
        return [{c.name: getattr(t, c.name) for c in Teacher.__table__.columns}
                for t in session.scalars(select(Teacher).order_by(Teacher.id))]