from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen import canvas

from app.core.paths import AppPaths

ROWS = (("Admission No", "admission_no"), ("Student name", "name"), ("Gender", "gender"),
        ("Date of birth", "date_of_birth"), ("Father/Guardian", "guardian_name"),
        ("Relation", "relation"), ("Phone", "phone"), ("Address", "address"),
        ("Previous school", "previous_school"), ("Admission date", "admission_date"))


def admission_form(paths: AppPaths, student: dict) -> Path:
    target = paths.root / "documents/admission_forms" / f"{student['admission_no']}.pdf"
    width, height = A4
    pdf = canvas.Canvas(str(target), pagesize=A4)
    pdf.setFont("Helvetica-Bold", 18)
    pdf.drawCentredString(width / 2, height - 60, "Student Admission Form")
    photo = paths.root / student["photo_path"] if student["photo_path"] else None
    if photo and photo.is_file():
        pdf.drawImage(str(photo), width - 150, height - 200, 100, 120, preserveAspectRatio=True)
    y = height - 230
    for label, key in ROWS:
        value = student[key]
        if hasattr(value, "strftime"):
            value = value.strftime("%d-%m-%Y")
        pdf.setFont("Helvetica-Bold", 11)
        pdf.drawString(50, y, label)
        pdf.setFont("Helvetica", 11)
        for line in simpleSplit(str(value or "-"), "Helvetica", 11, width - 230) or ["-"]:
            pdf.drawString(180, y, line)
            y -= 16
        y -= 12
    pdf.line(50, 90, 210, 90)
    pdf.drawString(50, 75, "Parent's signature")
    pdf.line(width - 210, 90, width - 50, 90)
    pdf.drawString(width - 210, 75, "Principal's signature")
    pdf.save()
    return target