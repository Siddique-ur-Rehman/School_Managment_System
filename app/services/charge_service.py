from datetime import date

from sqlalchemy import select

from app.database.connection import session_scope
from app.database.models import (Enrollment, FeeInvoice,FeeConcession, FeeInvoiceItem, FeeStructure,
                                 Section, Student)
from app.services.payment_service import pending
from app.utils.money import to_paisa


def one_off_fees(engine, session_id) -> list[tuple]:
    """Choices of (enrollment_id, fee_id) for admission and other charges."""
    with session_scope(engine) as session:
        rows = session.execute(
            select(Enrollment.id, FeeStructure.id, Student.name, Student.admission_no,
                   FeeStructure.name)
            .join(Student, Student.id == Enrollment.student_id)
            .join(Section, Section.id == Enrollment.section_id)
            .join(FeeStructure, (FeeStructure.class_id == Section.class_id)
                  & (FeeStructure.session_id == Enrollment.session_id))
            .where(Enrollment.session_id == session_id, Student.status == "active",
                   FeeStructure.fee_type != "monthly")
            .order_by(Student.name))
        return [((e, f), f"{name} ({number}) - {fee}") for e, f, name, number, fee in rows]


def charge(engine, enrollment_id: int, fee_id: int, due_date) -> None:
    with session_scope(engine) as session:
        fee = session.get(FeeStructure, fee_id)
        if session.scalar(select(FeeInvoice).where(
                FeeInvoice.enrollment_id == enrollment_id, FeeInvoice.period == fee.name)):
            raise ValueError("This student is already charged this fee.")
        items = [(fee.name, fee.amount_paisa)]
        if fee.fee_type == "admission":  # concession is for the admission fee only
            student_id = session.get(Enrollment, enrollment_id).student_id
            concession = session.get(FeeConcession, student_id)
            if concession and concession.amount_paisa:
                items.append(("Concession", -min(concession.amount_paisa, fee.amount_paisa)))
        invoice = FeeInvoice(enrollment_id=enrollment_id, period=fee.name, due_date=due_date,
                             total_paisa=sum(amount for _, amount in items))
        session.add(invoice)
        session.flush()
        session.add_all(FeeInvoiceItem(invoice_id=invoice.id, description=d, amount_paisa=a)
                        for d, a in items)


def apply_late_fine(engine, session_id, amount: str, today: date | None = None) -> int:
    """Fine each overdue unpaid invoice once."""
    paisa, today = to_paisa(amount), today or date.today()
    if paisa <= 0:
        raise ValueError("Enter the fine amount.")
    unpaid = [row[0] for row in pending(engine, session_id)]
    count = 0
    with session_scope(engine) as session:
        for invoice_id in unpaid:
            invoice = session.get(FeeInvoice, invoice_id)
            fined = session.scalar(select(FeeInvoiceItem).where(
                FeeInvoiceItem.invoice_id == invoice_id,
                FeeInvoiceItem.description == "Late Fine"))
            if invoice.due_date < today and not fined:
                invoice.total_paisa += paisa
                session.add(FeeInvoiceItem(invoice_id=invoice_id, description="Late Fine",
                                           amount_paisa=paisa))
                count += 1
    return count