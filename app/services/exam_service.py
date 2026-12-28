from decimal import Decimal, InvalidOperation

from sqlalchemy import func, select

from app.database.connection import session_scope
from app.database.models import (AcademicSession, AuditLog, ClassSubject, Enrollment, Exam,
                                 ExamSubject, Mark, Section, Student, Subject)

EXAM_TYPES = ("Monthly Test", "Midterm", "Final", "Annual")


def to_marks(text: str) -> int:
    try:
        value = Decimal(text.strip())
        if not 0 <= value <= 1000 or value != value.quantize(Decimal("0.01")):
            raise ValueError
    except (InvalidOperation, ValueError):
        raise ValueError(f"'{text}' is not a valid mark.") from None
    return int(value * 100)


def show_marks(value: int | None) -> str:
    return "A" if value is None else f"{value / 100:g}"


def create_exam(engine, session_id, name: str, exam_type: str) -> None:
    name = name.strip()
    if not (session_id and name and exam_type in EXAM_TYPES):
        raise ValueError("Choose a session and enter the exam name.")
    with session_scope(engine) as session:
        if session.scalar(select(Exam).where(
                Exam.session_id == session_id, func.lower(Exam.name) == name.lower())):
            raise ValueError("This exam already exists.")
        session.add(Exam(session_id=session_id, name=name, exam_type=exam_type))


def exams(engine) -> list[tuple]:
    with session_scope(engine) as session:
        query = (select(Exam.id, Exam.name, AcademicSession.name)
                 .join(AcademicSession, AcademicSession.id == Exam.session_id)
                 .order_by(Exam.id.desc()))
        return [(i, f"{name} ({year})") for i, name, year in session.execute(query)]


def class_subjects(engine, class_id) -> list[tuple]:
    with session_scope(engine) as session:
        query = (select(ClassSubject.id, Subject.name)
                 .join(Subject, Subject.id == ClassSubject.subject_id)
                 .where(ClassSubject.class_id == class_id).order_by(Subject.name))
        return [tuple(row) for row in session.execute(query)]


def set_exam_subject(engine, exam_id, class_subject_id, total: str, passing: str) -> None:
    total_value, passing_value = to_marks(total), to_marks(passing)
    if not (exam_id and class_subject_id):
        raise ValueError("Choose an exam and a subject.")
    if not 0 <= passing_value <= total_value or total_value == 0:
        raise ValueError("Passing marks cannot be more than total marks.")
    with session_scope(engine) as session:
        row = session.scalar(select(ExamSubject).where(
            ExamSubject.exam_id == exam_id,
            ExamSubject.class_subject_id == class_subject_id))
        if row is None:
            row = ExamSubject(exam_id=exam_id, class_subject_id=class_subject_id)
            session.add(row)
        else:
            highest = session.scalar(select(func.max(Mark.obtained))
                                     .where(Mark.exam_subject_id == row.id))
            if highest is not None and highest > total_value:
                raise ValueError("Some entered marks are higher than this total.")
        row.total, row.passing = total_value, passing_value


def paper_choices(engine, exam_id, section_id) -> list[tuple]:
    """Subjects of this exam for the section's class."""
    if not (exam_id and section_id):
        return []
    with session_scope(engine) as session:
        class_id = session.get(Section, section_id).class_id
        query = (select(ExamSubject, Subject.name)
                 .join(ClassSubject, ClassSubject.id == ExamSubject.class_subject_id)
                 .join(Subject, Subject.id == ClassSubject.subject_id)
                 .where(ExamSubject.exam_id == exam_id, ClassSubject.class_id == class_id)
                 .order_by(Subject.name))
        return [(p.id, f"{name} (total {show_marks(p.total)}, pass {show_marks(p.passing)})")
                for p, name in session.execute(query)]


def mark_sheet(engine, paper_id, section_id) -> list[tuple]:
    """[(enrollment_id, student, text already entered)]"""
    if not (paper_id and section_id):
        return []
    with session_scope(engine) as session:
        exam = session.get(Exam, session.get(ExamSubject, paper_id).exam_id)
        saved = {m.enrollment_id: show_marks(m.obtained) for m in session.scalars(
            select(Mark).where(Mark.exam_subject_id == paper_id))}
        query = (select(Enrollment.id, Student)
                 .join(Student, Student.id == Enrollment.student_id)
                 .where(Enrollment.session_id == exam.session_id,
                        Enrollment.section_id == section_id)
                 .order_by(Student.name))
        return [(e, f"{s.name} ({s.admission_no})", saved.get(e, ""))
                for e, s in session.execute(query) if e in saved or s.status == "active"]


def save_marks(engine, paper_id, entries: dict[int, str]) -> None:
    """A = absent, blank = skip. All are saved, or none."""
    with session_scope(engine) as session:
        paper = session.get(ExamSubject, paper_id) if paper_id else None
        if paper is None:
            raise ValueError("Choose a subject.")
        for enrollment_id, text in entries.items():
            text = text.strip()
            if not text:
                continue
            value = None if text.upper() == "A" else to_marks(text)
            if value is not None and value > paper.total:
                raise ValueError(f"{text} is more than the total {show_marks(paper.total)}.")
            row = session.scalar(select(Mark).where(
                Mark.exam_subject_id == paper_id, Mark.enrollment_id == enrollment_id))
            if row is None:
                session.add(Mark(exam_subject_id=paper_id, enrollment_id=enrollment_id,
                                 obtained=value))
            elif row.obtained != value:
                session.add(AuditLog(action="mark edited", details=(
                    f"mark {row.id}: {show_marks(row.obtained)} -> {show_marks(value)}")))
                row.obtained = value