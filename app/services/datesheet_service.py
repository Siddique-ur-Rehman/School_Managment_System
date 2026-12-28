from datetime import date, time
from pathlib import Path

from reportlab.lib.utils import simpleSplit
from sqlalchemy import select

from app.core.paths import AppPaths
from app.database.connection import session_scope
from app.database.models import ClassSubject, Exam, ExamSubject, SchoolClass, Subject
from app.services.export_service import to_pdf


def _papers(session, exam_id, class_id):
    return session.execute(
        select(ExamSubject, Subject.name)
        .join(ClassSubject, ClassSubject.id == ExamSubject.class_subject_id)
        .join(Subject, Subject.id == ClassSubject.subject_id)
        .where(ExamSubject.exam_id == exam_id, ClassSubject.class_id == class_id)
        .order_by(ExamSubject.exam_date, ExamSubject.start_time, Subject.name)).all()


def paper_choices(engine, exam_id, class_id) -> list[tuple]:
    with session_scope(engine) as session:
        return [(p.id, name) for p, name in _papers(session, exam_id, class_id)]


def schedule(engine, paper_id, day: date, start: time, end: time) -> None:
    if not paper_id:
        raise ValueError("Choose a subject. Add it to the exam first.")
    if end <= start:
        raise ValueError("End time must be after start time.")
    with session_scope(engine) as session:
        paper = session.get(ExamSubject, paper_id)
        class_id = session.get(ClassSubject, paper.class_subject_id).class_id
        clash = session.execute(
            select(Subject.name, Exam.name)
            .select_from(ExamSubject)
            .join(Exam, Exam.id == ExamSubject.exam_id)
            .join(ClassSubject, ClassSubject.id == ExamSubject.class_subject_id)
            .join(Subject, Subject.id == ClassSubject.subject_id)
            .where(ClassSubject.class_id == class_id, ExamSubject.id != paper_id,
                   ExamSubject.exam_date == day, ExamSubject.start_time < end,
                   ExamSubject.end_time > start)).first()
        if clash:
            raise ValueError(f"Clashes with {clash[0]} ({clash[1]}) for this class.")
        paper.exam_date, paper.start_time, paper.end_time = day, start, end


def instructions(engine, exam_id) -> str:
    with session_scope(engine) as session:
        exam = session.get(Exam, exam_id) if exam_id else None
        return (exam.instructions or "") if exam else ""


def save_instructions(engine, exam_id, text: str) -> None:
    if not exam_id:
        raise ValueError("Choose an exam.")
    if len(text) > 600:
        raise ValueError("Keep instructions under 600 characters.")
    with session_scope(engine) as session:
        session.get(Exam, exam_id).instructions = text.strip() or None


def date_sheet(engine, exam_id, class_id):
    """Returns (title, headers, rows) for scheduled subjects."""
    if not (exam_id and class_id):
        raise ValueError("Choose an exam and a class.")
    with session_scope(engine) as session:
        rows = [(f"{p.exam_date:%d-%m-%Y}", f"{p.exam_date:%A}", name,
                 f"{p.start_time:%I:%M %p}", f"{p.end_time:%I:%M %p}")
                for p, name in _papers(session, exam_id, class_id) if p.exam_date]
        if not rows:
            raise ValueError("No subject is scheduled yet.")
        title = (f"Date Sheet - {session.get(Exam, exam_id).name} - "
                 f"{session.get(SchoolClass, class_id).name}")
    return title, ["Date", "Day", "Subject", "Starts", "Ends"], rows


def date_sheet_pdf(engine, paths: AppPaths, school: dict, exam_id, class_id) -> Path:
    title, headers, rows = date_sheet(engine, exam_id, class_id)
    notes = []
    for line in instructions(engine, exam_id).splitlines():
        notes += simpleSplit(line, "Helvetica", 9, 450)
    if notes:
        rows = rows + [("Instructions:", "", "", "", "")]
        rows += [(note, "", "", "", "") for note in notes]
    return to_pdf(paths, school, title, headers, rows,
                  merge_from=len(rows) - len(notes) if notes else None)