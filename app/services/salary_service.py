import logging
from datetime import date

from sqlalchemy import select

from app.database.connection import session_scope
from app.database.models import SalaryPayment, Teacher
from app.services.fee_report_service import Money
from app.utils.money import to_paisa

HEADERS = ["ID", "Name", "Salary", "Status", "Paid", "Paid on"]


def month_sheet(engine, month: str):
    """Returns (rows, keys); each key is (teacher_id, payment_id or None)."""
    with session_scope(engine) as session:
        paid = {p.teacher_id: p for p in session.scalars(select(SalaryPayment).where(
            SalaryPayment.month == month, SalaryPayment.void_reason.is_(None)))}
        rows, keys = [], []
        for t in session.scalars(select(Teacher).order_by(Teacher.name)):
            payment = paid.get(t.id)
            if not payment and (t.status != "active" or f"{t.joining_date:%Y-%m}" > month):
                continue
            rows.append((t.teacher_no, t.name, Money(t.salary_paisa),
                         "Paid" if payment else "Not paid",
                         Money(payment.amount_paisa) if payment else "-",
                         f"{payment.paid_on:%d-%m-%Y}" if payment else "-"))
            keys.append((t.id, payment.id if payment else None))
        return rows, keys


def pay_salary(engine, teacher_id: int, month: str, amount: str) -> None:
    paisa = to_paisa(amount)
    if paisa <= 0:
        raise ValueError("Amount must be more than zero.")
    if month > f"{date.today():%Y-%m}":
        raise ValueError("Salary cannot be issued for a future month.")
    with session_scope(engine) as session:
        if session.scalar(select(SalaryPayment).where(
                SalaryPayment.teacher_id == teacher_id, SalaryPayment.month == month,
                SalaryPayment.void_reason.is_(None))):
            raise ValueError("Salary for this month is already issued.")
        session.add(SalaryPayment(teacher_id=teacher_id, month=month, amount_paisa=paisa,
                                  paid_on=date.today()))


def cancel_salary(engine, payment_id: int, reason: str) -> None:
    if not reason.strip():
        raise ValueError("Enter the reason for cancelling.")
    with session_scope(engine) as session:
        session.get(SalaryPayment, payment_id).void_reason = reason.strip()
    logging.info("Salary payment %s cancelled: %s", payment_id, reason)