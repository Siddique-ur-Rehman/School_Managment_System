import logging

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.database.connection import session_scope
from app.database.models import AcademicSession, Enrollment, SchoolClass, Section, Student


def _add(engine, row) -> None:
    if not row.name:
        raise ValueError("Enter a name.")
    try:
        with session_scope(engine) as session:
            model = type(row)
            query = select(model).where(func.lower(model.name) == row.name.lower())
            if model is Section:
                query = query.where(Section.class_id == row.class_id)
            if session.scalar(query):
                raise ValueError(f"'{row.name}' already exists.")
            session.add(row)
    except IntegrityError:
        raise ValueError("Could not save. Check for a duplicate.") from None


def add_session(engine, name: str) -> None:
    _add(engine, AcademicSession(name=name.strip()))


def add_class(engine, name: str) -> None:
    _add(engine, SchoolClass(name=name.strip()))


def add_section(engine, class_id: int, name: str) -> None:
    if not class_id:
        raise ValueError("Add a class first.")
    _add(engine, Section(class_id=class_id, name=name.strip().upper()))


def _pairs(engine, query) -> list[tuple]:
    with session_scope(engine) as session:
        return [tuple(row) for row in session.execute(query)]


def sessions(engine):
    return _pairs(engine, select(AcademicSession.id, AcademicSession.name)
                  .order_by(AcademicSession.name.desc()))


def classes(engine):
    return _pairs(engine, select(SchoolClass.id, SchoolClass.name).order_by(SchoolClass.id))


def sections(engine):
    rows = _pairs(engine, select(Section.id, SchoolClass.name, Section.name)
                  .join(SchoolClass, SchoolClass.id == Section.class_id)
                  .order_by(SchoolClass.id, Section.name))
    return [(section_id, f"{school_class} - {name}") for section_id, school_class, name in rows]


def active_students(engine):
    rows = _pairs(engine, select(Student.id, Student.admission_no, Student.name)
                  .where(Student.status == "active").order_by(Student.name))
    return [(student_id, f"{name} ({number})") for student_id, number, name in rows]


def class_list(engine, session_id: int, section_id: int):
    return _pairs(engine, select(Student.admission_no, Student.name, Student.status)
                  .join(Enrollment, Enrollment.student_id == Student.id)
                  .where(Enrollment.session_id == session_id, Enrollment.section_id == section_id)
                  .order_by(Student.name))


def assign_student(engine, student_id: int, session_id: int, section_id: int) -> None:
    """One enrollment per session. Other sessions are never changed."""
    if not (student_id and session_id and section_id):
        raise ValueError("Choose a session, a section and a student.")
    with session_scope(engine) as session:
        row = session.scalar(select(Enrollment).where(
            Enrollment.student_id == student_id, Enrollment.session_id == session_id))
        if row:
            logging.info("Student %s moved from section %s to %s",
                         student_id, row.section_id, section_id)
            row.section_id = section_id
        else:
            session.add(Enrollment(student_id=student_id, session_id=session_id,
                                   section_id=section_id))

def assign_by_number(engine, admission_no: str, session_id: int, section_id: int) -> None:
    with session_scope(engine) as session:
        student_id = session.scalar(select(Student.id).where(Student.admission_no == admission_no))
    assign_student(engine, student_id, session_id, section_id)