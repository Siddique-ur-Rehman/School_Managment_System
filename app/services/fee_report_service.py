from datetime import date

from sqlalchemy import func, select

from app.database.connection import session_scope
from app.database.models import (Enrollment, FeeInvoice, FeePayment, Guardian, Student,
                                 StudentGuardian)


class Money(int):
    """An amount in paisa, so screens and exports know how to format it."""


REPORTS = ("Daily collection", "Monthly collection", "Pending fees", "Defaulters",
           "Student fee history")


def _with_total(headers, rows, column):
    total = Money(sum(row[column] for row in rows))
    footer = ["Total"] + [""] * (len(headers) - 1)
    footer[column] = total
    return headers, rows + [tuple(footer)]


def _invoices(session, student_id=None):
    """(invoice, student, balance) for every session."""
    paid = dict(session.execute(
        select(FeePayment.invoice_id, func.sum(FeePayment.amount_paisa))
        .where(FeePayment.void_reason.is_(None)).group_by(FeePayment.invoice_id)).all())
    query = (select(FeeInvoice, Student)
             .join(Enrollment, Enrollment.id == FeeInvoice.enrollment_id)
             .join(Student, Student.id == Enrollment.student_id)
             .order_by(Student.name, FeeInvoice.due_date))
    if student_id:
        query = query.where(Student.id == student_id)
    return [(i, s, Money(i.total_paisa - paid.get(i.id, 0))) for i, s in session.execute(query)]


def _collection(session, day: date, monthly: bool):
    start = day.replace(day=1) if monthly else day
    query = (select(FeePayment, Student)
             .join(FeeInvoice, FeeInvoice.id == FeePayment.invoice_id)
             .join(Enrollment, Enrollment.id == FeeInvoice.enrollment_id)
             .join(Student, Student.id == Enrollment.student_id)
             .where(FeePayment.void_reason.is_(None), FeePayment.paid_on >= start)
             .order_by(FeePayment.id))
    rows = [(f"RCP-{p.id:05d}", f"{p.paid_on:%d-%m-%Y}", s.name, Money(p.amount_paisa))
            for p, s in session.execute(query)
            if (p.paid_on.strftime("%Y-%m") == f"{day:%Y-%m}" if monthly else p.paid_on == day)]
    return _with_total(("Receipt", "Date", "Student", "Amount"), rows, 3)


def build(engine, report: str, day: date, student_id=None, today: date | None = None):
    """Returns (title, headers, rows)."""
    today = today or date.today()
    with session_scope(engine) as session:
        title = report
        if report in ("Daily collection", "Monthly collection"):
            monthly = report.startswith("Monthly")
            title += f" - {day:%m-%Y}" if monthly else f" - {day:%d-%m-%Y}"
            headers, rows = _collection(session, day, monthly)
        elif report == "Pending fees":
            rows = [(s.admission_no, s.name, i.period, f"{i.due_date:%d-%m-%Y}", b)
                    for i, s, b in _invoices(session) if b > 0]
            headers, rows = _with_total(("Admission No", "Student", "Fee for", "Due", "Balance"),
                                        rows, 4)
        elif report == "Defaulters":
            owed = {}
            for invoice, student, balance in _invoices(session):
                if balance > 0 and invoice.due_date < today:
                    owed[student] = owed.get(student, 0) + balance
            phones = dict(session.execute(
                select(StudentGuardian.student_id, Guardian.phone)
                .join(Guardian, Guardian.id == StudentGuardian.guardian_id)).all())
            rows = [(s.admission_no, s.name, phones.get(s.id) or "-", Money(amount))
                    for s, amount in owed.items()]
            headers, rows = _with_total(("Admission No", "Student", "Phone", "Overdue"), rows, 3)
        else:
            if not student_id:
                raise ValueError("Choose a student.")
            found = _invoices(session, student_id)
            rows = [(i.period, f"{i.due_date:%d-%m-%Y}", Money(i.total_paisa),
                     Money(i.total_paisa - b), b) for i, _, b in found]
            if found:
                title += f" - {found[0][1].name} ({found[0][1].admission_no})"
            headers, rows = _with_total(("Fee for", "Due", "Total", "Paid", "Balance"), rows, 4)
        return title, headers, rows


def all_students(engine) -> list[tuple]:
    with session_scope(engine) as session:
        return [(s.id, f"{s.name} ({s.admission_no})")
                for s in session.scalars(select(Student).order_by(Student.name))]