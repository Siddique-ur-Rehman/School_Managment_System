from app.core.paths import AppPaths
from app.services.school_service import LOGO


def draw_header(pdf, paths: AppPaths, school: dict, title: str, width, height) -> None:
    """Logo, school details and document title. Used by every PDF."""
    logo = paths.root / LOGO
    if logo.is_file():
        pdf.drawImage(str(logo), 40, height - 95, 65, 65, mask="auto",
                      preserveAspectRatio=True)
    pdf.setFont("Helvetica-Bold", 18)
    pdf.drawCentredString(width / 2, height - 50, school.get("name", ""))
    pdf.setFont("Helvetica", 10)
    details = [school.get("address"), school.get("phone")]
    pdf.drawCentredString(width / 2, height - 68, "  |  ".join(d for d in details if d))
    pdf.setFont("Helvetica-Bold", 14)
    pdf.drawCentredString(width / 2, height - 100, title)