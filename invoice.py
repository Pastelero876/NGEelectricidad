from __future__ import annotations

from typing import Iterable

from models import Client, Job

try:
    from reportlab.lib.pagesizes import A4
    from reportlab.pdfgen import canvas
except Exception:  # pragma: no cover - reportlab optional
    A4 = None
    canvas = None


def generate_invoice_pdf(client: Client, jobs: Iterable[Job], filename: str) -> None:
    """Genera una factura en PDF usando reportlab."""

    if canvas is None or A4 is None:
        raise RuntimeError("reportlab no está disponible")

    c = canvas.Canvas(filename, pagesize=A4)
    width, height = A4
    y = height - 50

    c.setFont("Helvetica-Bold", 16)
    c.drawString(50, y, f"Factura para {client.name}")
    y -= 25
    c.setFont("Helvetica", 12)
    c.drawString(50, y, client.address)
    y -= 40

    total = 0.0
    for job in jobs:
        c.drawString(50, y, job.description)
        c.drawRightString(width - 50, y, f"{job.cost:.2f} €")
        total += job.cost
        y -= 20
        if y < 80:
            c.showPage()
            y = height - 50
    c.drawString(50, y - 20, f"Total: {total:.2f} €")
    c.save()
