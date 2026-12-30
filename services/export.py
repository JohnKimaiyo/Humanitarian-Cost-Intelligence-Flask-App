import base64
import io
from xml.sax.saxutils import escape

from openpyxl import Workbook
from openpyxl.drawing.image import Image as XLImage
from openpyxl.styles import Font
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4, landscape
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.utils import ImageReader
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table


def picture(result):
    data = result.get("image")
    return io.BytesIO(base64.b64decode(data.split(",")[1])) if data else None


def to_excel(result):
    wb = Workbook()
    ws = wb.active
    ws.title = "Results"
    table = result["table"]
    rows = [[result["title"]], [result["text"]], [], table["columns"], *table["data"]]
    for row in rows:
        ws.append(row)
    for row in ws.iter_rows():
        for cell in row:
            if isinstance(cell.value, str):
                cell.data_type = "s"  # never run uploaded text as a formula
    ws["A1"].font = Font(bold=True, size=14)
    for cell in ws[4]:
        cell.font = Font(bold=True)
        ws.column_dimensions[cell.column_letter].width = 24
    img = picture(result)
    if img:
        chart = XLImage(img)
        chart.height, chart.width = chart.height * 640 / chart.width, 640
        wb.create_sheet("Chart").add_image(chart, "A1")
    out = io.BytesIO()
    wb.save(out)
    out.seek(0)
    return out


def to_pdf(result):
    out = io.BytesIO()
    doc = SimpleDocTemplate(out, pagesize=landscape(A4))
    style = getSampleStyleSheet()
    cell = lambda v: Paragraph(escape("" if v is None else str(v)), style["BodyText"])
    story = [Paragraph(escape(result["title"]), style["Title"]),
             Paragraph(escape(result["text"]), style["BodyText"]), Spacer(1, 12)]
    img = picture(result)
    if img:
        w, h = ImageReader(img).getSize()
        scale = min(doc.width / w, 320 / h)
        img.seek(0)
        story += [Image(img, w * scale, h * scale), Spacer(1, 12)]
    table = result["table"]
    for start in range(0, len(table["columns"]), 6):  # split wide tables
        rows = [table["columns"], *table["data"]]
        part = [[cell(v) for v in row[start:start + 6]] for row in rows]
        story += [Table(part, repeatRows=1, colWidths=[doc.width / len(part[0])] * len(part[0]),
                        style=[("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
                               ("BACKGROUND", (0, 0), (-1, 0), colors.lightgrey)]),
                  Spacer(1, 12)]
    doc.build(story)
    out.seek(0)
    return out