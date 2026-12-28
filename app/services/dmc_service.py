from pathlib import Path

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen import canvas
from reportlab.platypus import Table, TableStyle
from sqlalchemy import select

from app.core.paths import AppPaths
from app.database.connection import session_scope
from app.database.models import (AcademicSession, Enrollment, Exam, Guardian, Mark,
                                 ResultRemark, ExamSubject, Student, StudentGuardian)
from app.services.exam_service import show_marks
from app.services.pdf_header import draw_header
from app.services.result_service import _data


def cards(engine, exam_id, section_id) -> list[dict]:
    """Everything printed on each student's card."""
    with session_scope(engine) as session:
        title, papers, _, _, results = _data(session, exam_id, section_id)
        exam = session.get(Exam, exam_id)
        year = session.get(AcademicSession, exam.session_id).name
        for r in results:
            student = session.get(Student, r["student_id"])
            guardian = session.scalar(
                select(Guardian.name)
                .join(StudentGuardian, StudentGuardian.guardian_id == Guardian.id)
                .where(StudentGuardian.student_id == student.id))
            remark = session.get(ResultRemark, (exam_id, student.id))
            r.update(guardian=guardian or "-", photo=student.photo_path, session=year,
                     exam=exam.name, class_name=title.split(" - ", 1)[1],
                     remark=remark.remark if remark else "",
                     subjects=[(name, show_marks(p.total), mark)
                               for (p, name), mark in zip(papers, r["marks"])])
        return results


def save_remark(engine, exam_id, student_id, text: str) -> None:
    if not (exam_id and student_id):
        raise ValueError("Choose an exam and a student.")
    if len(text) > 250:
        raise ValueError("Keep the remark under 250 characters.")
    with session_scope(engine) as session:
        session.merge(ResultRemark(exam_id=exam_id, student_id=student_id, remark=text.strip()))


def history(engine, student_id) -> list[tuple]:
    """Results of every exam the student has marks in."""
    with session_scope(engine) as session:
        found = session.execute(
            select(ExamSubject.exam_id, Enrollment.section_id)
            .join(Mark, Mark.exam_subject_id == ExamSubject.id)
            .join(Enrollment, Enrollment.id == Mark.enrollment_id)
            .where(Enrollment.student_id == student_id)
            .distinct().order_by(ExamSubject.exam_id)).all()
    rows = []
    for exam_id, section_id in found:
        for card in cards(engine, exam_id, section_id):
            if card["student_id"] == student_id:
                rows.append((card["session"], card["exam"], f"{card['percent']:.1f}",
                             card["grade"], card["status"]))
    return rows


def _draw(pdf, paths: AppPaths, school: dict, card: dict) -> None:
    width, height = A4
    draw_header(pdf, paths, school, "Detailed Marks Certificate", width, height)
    photo = paths.root / card["photo"] if card["photo"] else None
    if photo and photo.is_file():
        pdf.drawImage(str(photo), width - 150, height - 240, 100, 120, preserveAspectRatio=True)
    info = (("Name", card["name"]), ("Father/Guardian", card["guardian"]),
            ("Admission No", card["number"]), ("Class", card["class_name"]),
            ("Session", card["session"]), ("Examination", card["exam"]))
    pdf.setFont("Helvetica", 11)
    for index, (label, value) in enumerate(info):
        y = height - 135 - index * 18
        pdf.drawString(50, y, f"{label}:")
        pdf.drawString(160, y, value)
    data = [["Subject", "Total Marks", "Obtained Marks"], *map(list, card["subjects"]),
            ["Grand Total", show_marks(card["total"]), show_marks(card["obtained"])]]
    table = Table(data, colWidths=[255, 120, 120])
    table.setStyle(TableStyle([("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                               ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
                               ("FONTNAME", (0, -1), (-1, -1), "Helvetica-Bold"),
                               ("ALIGN", (1, 0), (-1, -1), "CENTER")]))
    _, table_height = table.wrapOn(pdf, width, height)
    y = height - 265 - table_height
    table.drawOn(pdf, 50, y)
    pdf.setFont("Helvetica-Bold", 11)
    pdf.drawString(50, y - 30, f"Percentage: {card['percent']:.1f}%     Grade: {card['grade']}"
                   f"     Position: {card['position']}     Result: {card['status']}")
    pdf.setFont("Helvetica", 11)
    lines = simpleSplit(f"Remarks: {card['remark'] or '-'}", "Helvetica", 11, width - 100)
    for index, line in enumerate(lines):
        pdf.drawString(50, y - 55 - index * 15, line)
    pdf.line(50, 70, 210, 70)
    pdf.drawString(50, 55, "Class teacher")
    pdf.line(width - 210, 70, width - 50, 70)
    pdf.drawString(width - 210, 55, "Principal's signature")
    pdf.showPage()


def dmc_pdf(paths: AppPaths, school: dict, chosen: list[dict]) -> Path:
    """One page per complete result."""
    complete = [c for c in chosen if c["status"] != "Incomplete"]
    if not complete:
        raise ValueError("Marks are incomplete. Enter all subjects first (A for absent).")
    name = complete[0]["number"] if len(complete) == 1 else "class"
    target = paths.root / "documents/reports" / f"DMC_{complete[0]['exam']}_{name}.pdf"
    target = target.with_name("".join(ch if ch.isalnum() or ch in "-_." else "_"
                                      for ch in target.name))
    pdf = canvas.Canvas(str(target), pagesize=A4)
    for card in complete:
        _draw(pdf, paths, school, card)
    pdf.save()
    return target