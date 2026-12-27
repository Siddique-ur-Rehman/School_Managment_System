from sqlalchemy import select

from app.database.connection import session_scope
from app.database.models import (Enrollment, FeeConcession, FeeInvoice, FeeInvoiceItem,
                                 FeeStructure, Section, Student)


def generate_monthly(engine, session_id, month: str, due_date) -> tuple[int, int]:
    """Create missing invoices for one month. Returns (created, students without fees)."""
    if not session_id:
        raise ValueError("Add an academic session first.")
    created = no_fee = 0
    with session_scope(engine) as session:
        done = set(session.scalars(select(FeeInvoice.enrollment_id)
                                   .where(FeeInvoice.period == month)))
        rows = session.execute(
            select(Enrollment, Section.class_id, Student)
            .join(Section, Section.id == Enrollment.section_id)
            .join(Student, Student.id == Enrollment.student_id)
            .where(Enrollment.session_id == session_id, Student.status == "active")).all()
        for enrollment, class_id, student in rows:
            if enrollment.id in done or f"{student.admission_date:%Y-%m}" > month:
                continue
            fees = session.scalars(select(FeeStructure).where(
                FeeStructure.session_id == session_id, FeeStructure.class_id == class_id,
                FeeStructure.fee_type == "monthly")).all()
            if not fees:
                no_fee += 1
                continue
            items = [(f.name, f.amount_paisa) for f in fees]
            total = sum(amount for _, amount in items)
            concession = session.get(FeeConcession, student.id)
            if concession and concession.amount_paisa:
                discount = min(concession.amount_paisa, total)
                items.append(("Concession", -discount))
                total -= discount
            invoice = FeeInvoice(enrollment_id=enrollment.id, period=month,
                                 due_date=due_date, total_paisa=total)
            session.add(invoice)
            session.flush()
            session.add_all(FeeInvoiceItem(invoice_id=invoice.id, description=d,
                                           amount_paisa=a) for d, a in items)
            created += 1
    return created, no_fee


def list_invoices(engine, session_id, month: str) -> list[tuple]:
    with session_scope(engine) as session:
        query = (select(FeeInvoice.id, Student.admission_no, Student.name,
                        FeeInvoice.total_paisa, FeeInvoice.due_date)
                 .join(Enrollment, Enrollment.id == FeeInvoice.enrollment_id)
                 .join(Student, Student.id == Enrollment.student_id)
                 .where(Enrollment.session_id == session_id, FeeInvoice.period == month)
                 .order_by(Student.name))
        return [tuple(row) for row in session.execute(query)]

def unassigned_count(engine, session_id) -> int:
    """Active students who have no class in this session, so get no invoice."""
    with session_scope(engine) as session:
        placed = select(Enrollment.student_id).where(Enrollment.session_id == session_id)
        return len(session.scalars(select(Student.id).where(
            Student.status == "active", Student.id.not_in(placed))).all())