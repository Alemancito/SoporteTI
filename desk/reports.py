"""Strategy: el contexto exporta el mismo conjunto de datos en PDF o XLSX."""
from abc import ABC, abstractmethod
from io import BytesIO
from django.http import HttpResponse
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib import colors
from reportlab.lib.pagesizes import landscape, A4
from xml.sax.saxutils import escape

HEADERS = ["Código","Asunto","Categoría","Prioridad","Técnico","Estado","Horas resolución"]
def rows_for(tickets):
    return [[t.code,t.title,str(t.category),t.get_priority_display(),str(t.technician or "Sin asignar"),t.get_status_display(),round((t.closed_at-t.created_at).total_seconds()/3600,2) if t.closed_at else "—"] for t in tickets]
class ExportStrategy(ABC):
    @abstractmethod
    def render(self, rows):
        pass
class ExcelStrategy(ExportStrategy):
    def render(self, rows):
        book = Workbook()
        sheet = book.active
        sheet.title = "Incidencias"
        sheet.append(HEADERS)
        for cell in sheet[1]:
            cell.font = Font(bold=True, color="FFFFFF")
            cell.fill = PatternFill("solid", fgColor="27466C")
        for row in rows:
            sheet.append(row)
            for cell in sheet[sheet.max_row]:
                if isinstance(cell.value,str):
                    cell.data_type = "s"
        for col,width in zip("ABCDEFG",[15,45,20,15,25,22,20]):
            sheet.column_dimensions[col].width = width
        sheet.freeze_panes = "A2"
        sheet.auto_filter.ref = sheet.dimensions
        stream = BytesIO()
        book.save(stream)
        return download(stream, "xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
class PdfStrategy(ExportStrategy):
    def render(self, rows):
        stream = BytesIO()
        style = getSampleStyleSheet()["BodyText"]
        data = [HEADERS]+[[Paragraph(escape(str(v)),style) for v in row] for row in rows]
        table = Table(data, repeatRows=1, colWidths=[62,160,75,65,100,100,86])
        table.setStyle(TableStyle([("BACKGROUND",(0,0),(-1,0),colors.HexColor("#dbeafe")),("GRID",(0,0),(-1,-1),0.3,colors.lightgrey),("VALIGN",(0,0),(-1,-1),"TOP")]))
        SimpleDocTemplate(stream,pagesize=landscape(A4),leftMargin=36,rightMargin=36).build([Paragraph("SoporteTI · Reporte de incidencias",getSampleStyleSheet()["Title"]),Spacer(1,12),table])
        return download(stream,"pdf","application/pdf")
def download(stream,ext,mime):
    response = HttpResponse(stream.getvalue(),content_type=mime)
    response["Content-Disposition"] = f'attachment; filename="incidencias.{ext}"'
    return response
class ReportGenerator:
    def __init__(self,strategy):
        self.strategy = strategy
    def export(self,tickets):
        return self.strategy.render(rows_for(tickets))
