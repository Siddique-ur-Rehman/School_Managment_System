from pathlib import Path

from reportlab.lib.pagesizes import A4
from reportlab.pdfgen import canvas

from app.core.paths import AppPaths
from app.services.pdf_header import draw_header
from app.utils.money import rupees


def fee_receipt(paths: AppPaths, data: dict, school: dict) -> Path:
    number = f"RCP-{data['id']:05d}"
    target = paths.root / "documents/receipts" / f"{number}.pdf"
    width, height = A4
    pdf = canvas.Canvas(str(target), pagesize=A4)
    draw_header(pdf, paths, school, "Fee Receipt", width, height)
    rows = (("Receipt No", number), ("Date", data["date"].strftime("%d-%m-%Y")),
            ("Student", data["name"]), ("Admission No", data["admission_no"]),
            ("Fee for", data["period"]), ("Invoice total", rupees(data["total"])),
            ("Paid now", rupees(data["paid"])), ("Balance", rupees(data["balance"])))
    pdf.setFont("Helvetica", 12)
    for index, (label, value) in enumerate(rows):
        y = height - 140 - index * 24
        pdf.drawString(60, y, label)
        pdf.drawString(220, y, value)
    pdf.line(width - 220, height - 370, width - 60, height - 370)
    pdf.drawString(width - 220, height - 386, "Received by")
    if data.get("cancelled"):
        pdf.setFont("Helvetica-Bold", 20)
        pdf.drawString(60, height - 390, "CANCELLED")
    pdf.save()
    return target