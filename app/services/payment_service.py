from datetime import date
import logging
from sqlalchemy import func, select

from app.database.connection import session_scope
from app.database.models import Enrollment, FeeInvoice, FeePayment, Student
from app.utils.money import to_paisa


def _paid(session, invoice_id, up_to=None) -> int:
    query = select(func.sum(FeePayment.amount_paisa)).where(
        FeePayment.invoice_id == invoice_id, FeePayment.void_reason.is_(None))
    if up_to:
        query = query.where(FeePayment.id <= up_to)
    return session.scalar(query) or 0


def pay(engine, invoice_id: int, amount: str, token: str) -> int:
    """Record a full or partial payment. Returns the payment id."""
    paisa = to_paisa(amount)
    with session_scope(engine) as session:
        invoice = session.get(FeeInvoice, invoice_id)
        if session.scalar(select(FeePayment).where(FeePayment.token == token)):
            raise ValueError("This payment is already saved.")
        if not 0 < paisa <= invoice.total_paisa - _paid(session, invoice_id):
            raise ValueError("Amount must be above zero and not more than the balance.")
        payment = FeePayment(invoice_id=invoice_id, amount_paisa=paisa,
                             paid_on=date.today(), token=token)
        session.add(payment)
        session.flush()
        return payment.id


def _invoices(session_id):
    return (select(FeeInvoice, Student)
            .join(Enrollment, Enrollment.id == FeeInvoice.enrollment_id)
            .join(Student, Student.id == Enrollment.student_id)
            .where(Enrollment.session_id == session_id))


def pending(engine, session_id) -> list[tuple]:
    with session_scope(engine) as session:
        rows = session.execute(_invoices(session_id).order_by(Student.name, FeeInvoice.period))
        result = [(i.id, f"{s.name} ({s.admission_no})", i.period, i.total_paisa,
                   i.total_paisa - _paid(session, i.id)) for i, s in rows.all()]
    return [row for row in result if row[4] > 0]


def payments(engine, session_id) -> list[tuple]:
    with session_scope(engine) as session:
        query = (_invoices(session_id).add_columns(FeePayment)
                 .join(FeePayment, FeePayment.invoice_id == FeeInvoice.id)
                 .order_by(FeePayment.id.desc()))
        return [(p.id, s.name, p.paid_on, p.amount_paisa, p.void_reason) for _, s, p in session.execute(query)]


def receipt_data(engine, payment_id: int) -> dict:
    with session_scope(engine) as session:
        payment = session.get(FeePayment, payment_id)
        invoice = session.get(FeeInvoice, payment.invoice_id)
        student = session.get(Student, session.get(Enrollment, invoice.enrollment_id).student_id)
        return {"id": payment.id, "date": payment.paid_on, "name": student.name,
                "admission_no": student.admission_no, "period": invoice.period,
                "total": invoice.total_paisa, "paid": payment.amount_paisa,
                "balance": invoice.total_paisa - _paid(session, invoice.id, payment.id),
                "cancelled": payment.void_reason}

    
def cancel_payment(engine, payment_id: int, reason: str) -> None:
    """The payment stays in the records but no longer counts."""
    reason = reason.strip()
    if not reason:
        raise ValueError("Enter the reason for cancelling.")
    with session_scope(engine) as session:
        payment = session.get(FeePayment, payment_id)
        if payment.void_reason:
            raise ValueError("This payment is already cancelled.")
        payment.void_reason = reason
    logging.info("Payment %s cancelled: %s", payment_id, reason)