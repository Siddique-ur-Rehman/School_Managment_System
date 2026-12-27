import logging

from sqlalchemy import select

from app.database.connection import session_scope
from app.database.models import (AcademicSession, Enrollment, SchoolClass, Section,
                                 Student)


def students_in(engine, session_id, section_id) -> list[tuple]:
    """Active students of one section: [(id, label)]."""
    with session_scope(engine) as session:
        query = (select(Student).join(Enrollment, Enrollment.student_id == Student.id)
                 .where(Enrollment.session_id == session_id,
                        Enrollment.section_id == section_id, Student.status == "active")
                 .order_by(Student.name))
        return [(s.id, f"{s.name} ({s.admission_no})") for s in session.scalars(query)]


def promote(engine, student_ids, from_session, to_session, to_section) -> int:
    """Add new enrollments. Old ones are never changed. All or nothing."""
    if not (student_ids and from_session and to_session and to_section):
        raise ValueError("Choose students, the new session and the new section.")
    with session_scope(engine) as session:
        old = session.get(AcademicSession, from_session)
        new = session.get(AcademicSession, to_session)
        if new.name <= old.name:
            raise ValueError("The new session must be later than the current one.")
        done = set(session.scalars(select(Enrollment.student_id)
                                   .where(Enrollment.session_id == to_session)))
        added = [i for i in student_ids if i not in done]
        session.add_all(Enrollment(student_id=i, session_id=to_session,
                                   section_id=to_section) for i in added)
    logging.info("Promoted %s students to session %s", len(added), to_session)
    return len(added)


def graduate(engine, student_ids) -> None:
    if not student_ids:
        raise ValueError("Choose at least one student.")
    with session_scope(engine) as session:
        for student_id in student_ids:
            session.get(Student, student_id).status = "graduated"
    logging.info("Graduated students %s", student_ids)


def history(engine, student_id) -> list[str]:
    with session_scope(engine) as session:
        query = (select(AcademicSession.name, SchoolClass.name, Section.name)
                 .select_from(Enrollment)
                 .join(AcademicSession, AcademicSession.id == Enrollment.session_id)
                 .join(Section, Section.id == Enrollment.section_id)
                 .join(SchoolClass, SchoolClass.id == Section.class_id)
                 .where(Enrollment.student_id == student_id)
                 .order_by(AcademicSession.name))
        return [f"{year}: {school_class} - {section}"
                for year, school_class, section in session.execute(query)]