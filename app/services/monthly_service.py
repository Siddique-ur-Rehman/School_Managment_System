from reportlab.lib.utils import simpleSplit
from sqlalchemy import select

from app.database.connection import session_scope
from app.database.models import Enrollment, MonthlyRecord, Student, StudentAttendance
from app.services import dmc_service
from app.services.attendance_report_service import percentage
from app.services.fee_report_service import _invoices
from app.utils.money import rupees

RATINGS = ("Excellent", "Good", "Satisfactory", "Needs Improvement")
FIELDS = ("exam_id", "homework", "participation", "behaviour", "comment")


def _enrollment(session, session_id, student_id):
    row = session.scalar(select(Enrollment).where(
        Enrollment.session_id == session_id, Enrollment.student_id == student_id))
    if row is None:
        raise ValueError("Choose a student who is in a class.")
    return row


def get_record(engine, session_id, student_id, month: str) -> dict | None:
    with session_scope(engine) as session:
        enrollment = _enrollment(session, session_id, student_id)
        row = session.scalar(select(MonthlyRecord).where(
            MonthlyRecord.enrollment_id == enrollment.id, MonthlyRecord.month == month))
        return {key: getattr(row, key) for key in FIELDS} if row else None


def save_record(engine, session_id, student_id, month: str, data: dict) -> None:
    if len(data["comment"]) > 400:
        raise ValueError("Keep the comment under 400 characters.")
    if any(data[k] not in RATINGS for k in ("homework", "participation", "behaviour")):
        raise ValueError("Choose all three ratings.")
    with session_scope(engine) as session:
        enrollment = _enrollment(session, session_id, student_id)
        row = session.scalar(select(MonthlyRecord).where(
            MonthlyRecord.enrollment_id == enrollment.id, MonthlyRecord.month == month))
        if row is None:
            row = MonthlyRecord(enrollment_id=enrollment.id, month=month)
            session.add(row)
        for key in FIELDS:
            setattr(row, key, data[key])


def _facts(engine, session_id, student_id, month: str) -> dict:
    """Attendance, test result and fee status, taken from the other modules."""
    record = get_record(engine, session_id, student_id, month)
    with session_scope(engine) as session:
        enrollment = _enrollment(session, session_id, student_id)
        section_id = enrollment.section_id
        days = session.execute(
            select(StudentAttendance.day, StudentAttendance.status)
            .where(StudentAttendance.enrollment_id == enrollment.id)).all()
        statuses = [s for day, s in days if f"{day:%Y-%m}" == month]
        bills = [(i, b) for i, _, b in _invoices(session, student_id) if i.period == month]
        fee = ("No invoice" if not bills else "Paid" if not sum(b for _, b in bills)
               else f"Pending {rupees(sum(b for _, b in bills))}")
    card = None
    if record and record["exam_id"]:
        try:
            card = next((c for c in dmc_service.cards(engine, record["exam_id"], section_id)
                         if c["student_id"] == student_id), None)
        except ValueError:
            card = None
    return {"record": record, "statuses": statuses, "fee": fee, "card": card}


def report(engine, session_id, student_id, month: str):
    """Returns (title, headers, rows) for one month."""
    facts = _facts(engine, session_id, student_id, month)
    record, statuses, card = facts["record"], facts["statuses"], facts["card"]
    if not record:
        raise ValueError("Save this month's record first.")
    with session_scope(engine) as session:
        student = session.get(Student, student_id)
        title = f"Monthly Report {month} - {student.name} ({student.admission_no})"
    rows = [("Attendance", f"{percentage(statuses)} ({len(statuses)} days marked)")]
    rows += [(s, str(statuses.count(s))) for s in ("Present", "Absent", "Leave", "Late")]
    if card:
        rows.append(("Test", card["exam"]))
        rows += [(name, f"{got} / {total}") for name, total, got in card["subjects"]]
        rows.append(("Test percentage", f"{card['percent']:.1f}% ({card['status']})"))
    rows += [("Homework", record["homework"]), ("Class participation", record["participation"]),
             ("Behaviour and discipline", record["behaviour"]), ("Fee status", facts["fee"])]
    lines = simpleSplit(record["comment"] or "-", "Helvetica", 9, 320)
    rows += [("Teacher's comment" if i == 0 else "", line) for i, line in enumerate(lines)]
    return title, ["Item", "Detail"], rows


def comparison(engine, session_id, student_id):
    """One row per saved month."""
    with session_scope(engine) as session:
        enrollment = _enrollment(session, session_id, student_id)
        months = session.scalars(select(MonthlyRecord.month).where(
            MonthlyRecord.enrollment_id == enrollment.id).order_by(MonthlyRecord.month)).all()
        student = session.get(Student, student_id)
        title = f"Month Comparison - {student.name} ({student.admission_no})"
    rows = []
    for month in months:
        f = _facts(engine, session_id, student_id, month)
        rows.append((month, percentage(f["statuses"]),
                     f"{f['card']['percent']:.1f}%" if f["card"] else "-",
                     f["record"]["homework"], f["record"]["participation"],
                     f["record"]["behaviour"], f["fee"]))
    headers = ["Month", "Attendance", "Test", "Homework", "Participation", "Behaviour", "Fee"]
    return title, headers, rows