import logging

from sqlalchemy import select

from app.database.connection import session_scope
from app.database.models import (ClassSubject, Section, Subject, Teacher,
                                 TeacherAssignment)


def add_subject_to_class(engine, class_id: int, name: str) -> None:
    """Creates the subject if it is new, then links it to the class."""
    name = name.strip()
    if not class_id or not name:
        raise ValueError("Choose a class and enter a subject.")
    with session_scope(engine) as session:
        subject = next((s for s in session.scalars(select(Subject))
                        if s.name.lower() == name.lower()), None)
        if subject is None:
            subject = Subject(name=name)
            session.add(subject)
            session.flush()
        if session.scalar(select(ClassSubject).where(
                ClassSubject.class_id == class_id, ClassSubject.subject_id == subject.id)):
            raise ValueError("This class already has that subject.")
        session.add(ClassSubject(class_id=class_id, subject_id=subject.id))


def active_teachers(engine) -> list[tuple]:
    with session_scope(engine) as session:
        query = select(Teacher).where(Teacher.status == "active").order_by(Teacher.name)
        return [(t.id, f"{t.name} ({t.teacher_no})") for t in session.scalars(query)]


def section_assignments(engine, session_id: int, section_id: int) -> list[tuple]:
    """[(subject_id, subject name, teacher name)], class teacher first."""
    if not (session_id and section_id):
        return []
    with session_scope(engine) as session:
        class_id = session.get(Section, section_id).class_id
        subjects = session.execute(
            select(Subject.id, Subject.name)
            .join(ClassSubject, ClassSubject.subject_id == Subject.id)
            .where(ClassSubject.class_id == class_id).order_by(Subject.name)).all()
        teachers = dict(session.execute(
            select(TeacherAssignment.subject_id, Teacher.name)
            .join(Teacher, Teacher.id == TeacherAssignment.teacher_id)
            .where(TeacherAssignment.session_id == session_id,
                   TeacherAssignment.section_id == section_id)).all())
    rows = [(None, "Class teacher")] + [tuple(row) for row in subjects]
    return [(subject_id, name, teachers.get(subject_id, "-")) for subject_id, name in rows]


def assign_teacher(engine, session_id, section_id, subject_id, teacher_id) -> None:
    if not (session_id and section_id and teacher_id):
        raise ValueError("Choose a session, a section and a teacher.")
    with session_scope(engine) as session:
        row = session.scalar(select(TeacherAssignment).where(
            TeacherAssignment.session_id == session_id,
            TeacherAssignment.section_id == section_id,
            TeacherAssignment.subject_id.is_(None) if subject_id is None
            else TeacherAssignment.subject_id == subject_id))
        if row:
            logging.info("Assignment %s: teacher %s replaced by %s",
                         row.id, row.teacher_id, teacher_id)
            row.teacher_id = teacher_id
        else:
            session.add(TeacherAssignment(session_id=session_id, section_id=section_id,
                                          subject_id=subject_id, teacher_id=teacher_id))