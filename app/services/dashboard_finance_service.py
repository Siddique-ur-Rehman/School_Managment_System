from datetime import date

from sqlalchemy import func, select

from app.database.connection import session_scope
from app.database.models import (ClassSubject, Exam, ExamSubject, FeeInvoice, FeePayment,
                                 SchoolClass)


def finance_summary(engine, today: date | None = None) -> dict:
    today = today or date.today()
    months = []  # last six months, oldest first
    for back in range(5, -1, -1):
        year, month = divmod(today.year * 12 + today.month - 1 - back, 12)
        months.append(f"{year}-{month + 1:02d}")
    with session_scope(engine) as session:
        valid = FeePayment.void_reason.is_(None)
        by_month = dict(session.execute(
            select(func.strftime("%Y-%m", FeePayment.paid_on), func.sum(FeePayment.amount_paisa))
            .where(valid).group_by(func.strftime("%Y-%m", FeePayment.paid_on))).all())
        billed = session.scalar(select(func.sum(FeeInvoice.total_paisa))) or 0
        paid = session.scalar(select(func.sum(FeePayment.amount_paisa)).where(valid)) or 0
        upcoming = session.execute(
            select(Exam.name, SchoolClass.name, func.min(ExamSubject.exam_date))
            .select_from(ExamSubject)
            .join(Exam, Exam.id == ExamSubject.exam_id)
            .join(ClassSubject, ClassSubject.id == ExamSubject.class_subject_id)
            .join(SchoolClass, SchoolClass.id == ClassSubject.class_id)
            .where(ExamSubject.exam_date >= today)
            .group_by(Exam.id, SchoolClass.id)
            .order_by(func.min(ExamSubject.exam_date))).all()
    return {"collected": by_month.get(months[-1], 0), "pending": billed - paid,
            "months": [(m, by_month.get(m, 0)) for m in months],
            "upcoming": [(exam, school_class, f"{day:%d-%m-%Y}")
                         for exam, school_class, day in upcoming]}