import logging

from sqlalchemy import select

from app.database.connection import session_scope
from app.database.models import FeeConcession, FeeStructure, Student
from app.utils.money import to_paisa

FEE_TYPES = ("monthly", "admission", "other")


def save_fee(engine, session_id, class_id, fee_type, name, amount: str) -> None:
    """Adds a fee, or changes the amount if this name already exists."""
    name, paisa = name.strip().title(), to_paisa(amount)
    if not (session_id and class_id and name and fee_type in FEE_TYPES):
        raise ValueError("Choose a session and class, and enter a fee name.")
    if paisa <= 0:
        raise ValueError("Amount must be more than zero.")
    with session_scope(engine) as session:
        row = session.scalar(select(FeeStructure).where(
            FeeStructure.session_id == session_id, FeeStructure.class_id == class_id,
            FeeStructure.name == name))
        if row is None:
            row = FeeStructure(session_id=session_id, class_id=class_id, name=name)
            session.add(row)
        else:
            logging.info("Fee %s changed from %s paisa to %s", row.id, row.amount_paisa, paisa)
        row.fee_type, row.amount_paisa = fee_type, paisa


def list_fees(engine, session_id, class_id) -> list[tuple]:
    with session_scope(engine) as session:
        query = select(FeeStructure).where(
            FeeStructure.session_id == session_id, FeeStructure.class_id == class_id
        ).order_by(FeeStructure.name)
        return [(f.name, f.fee_type, f.amount_paisa) for f in session.scalars(query)]


def set_concession(engine, student_id, amount: str, reason: str) -> None:
    paisa, reason = to_paisa(amount), reason.strip()
    if not (student_id and reason):
        raise ValueError("Choose a student and enter a reason.")
    with session_scope(engine) as session:
        row = session.get(FeeConcession, student_id)
        if row is None:
            row = FeeConcession(student_id=student_id)
            session.add(row)
        row.amount_paisa, row.reason = paisa, reason
    logging.info("Concession for student %s set to %s paisa", student_id, paisa)


def list_concessions(engine) -> list[tuple]:
    with session_scope(engine) as session:
        query = (select(Student.name, Student.admission_no, FeeConcession.amount_paisa,
                        FeeConcession.reason)
                 .join(Student, Student.id == FeeConcession.student_id)
                 .where(FeeConcession.amount_paisa > 0).order_by(Student.name))
        return [(f"{name} ({number})", paisa, reason)
                for name, number, paisa, reason in session.execute(query)]