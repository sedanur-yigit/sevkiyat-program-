"""Separate dispatch weight reports, derived exclusively from saved v5 records."""
from copy import copy
from datetime import date
from decimal import Decimal
from io import BytesIO
from pathlib import Path
import os
from xml.sax.saxutils import escape

from openpyxl import load_workbook
from openpyxl.styles import Alignment

TEMPLATE = Path(__file__).with_name('daily_report_template.xlsx')
TITLE = 'GÜNLÜK SEVKİYAT RAPORU'
HEADERS = ('No', 'UDT', 'FİRMA ADI', 'ÜRÜN DETAYI', 'TONAJ', 'ÜRÜN DETAYI', 'TONAJ')
COLUMNS = (1, 2, 3, 7, 12, 14, 18)


def report_rows(body):
    """One row per load; distinct product names, preserving entry order."""
    rows = []
    for index, customer in enumerate(body['customers'], 1):
        def names(group):
            return ' - '.join(dict.fromkeys(p['type'] for p in customer['products']
                                            if p.get('group', 'panel') == group))
        panel, post = names('panel'), names('post')
        def weight(key, detail):
            value = Decimal(str(customer.get(key) or 0))
            return float(value) if value or detail else None
        rows.append((index, customer['udt'], customer['name'], panel,
                     weight('panelkg', panel), post, weight('postkg', post)))
    return rows


def write_text(cell, value):
    cell.value = value
    if isinstance(value, str):
        cell.data_type = 's'  # User data is never an Excel formula.


def make_excel(records):
    book = load_workbook(TEMPLATE)
    template = book.active
    for day, body in records:
        sheet = book.copy_worksheet(template)
        sheet.title = date.fromisoformat(day).strftime('%d.%m.%y')
        sheet['P1'] = date.fromisoformat(day)
        sheet['P1'].number_format = 'd.mm.yyyy'
        rows = report_rows(body)
        count = max(10, len(rows))
        for index in range(count):
            start = 7 + 4 * index
            if index >= 10:
                for offset in range(4):
                    for col in range(1, 19):
                        sheet.cell(start + offset, col)._style = copy(template.cell(7 + offset, col)._style)
                    sheet.row_dimensions[start + offset].height = template.row_dimensions[7 + offset].height
                for merged in template.merged_cells.ranges:
                    if merged.min_row == 7:
                        sheet.merge_cells(start_row=start, end_row=start + 2,
                                          start_column=merged.min_col, end_column=merged.max_col)
            values = rows[index] if index < len(rows) else (index + 1, '', '', '', None, '', None)
            for col, value in zip(COLUMNS, values):
                cell = sheet.cell(start, col)
                write_text(cell, value)
                cell.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True, shrink_to_fit=False)
                if col in (12, 18):
                    cell.number_format = '0' if value is None or float(value).is_integer() else '0.00'
            # Allow long product lists and UDTs to wrap without clipping.
            line_count = max(2, len(str(values[1]).splitlines()),
                             (len(str(values[1])) + 8)//9,
                             (len(str(values[2])) + 23)//24,
                             (len(str(values[3])) + 32)//33,
                             (len(str(values[5])) + 28)//29)
            if line_count > 2:
                for offset in range(3):
                    sheet.row_dimensions[start + offset].height = max(10.95, line_count * 18 / 3)
        sheet.sheet_view.showGridLines = False
        sheet.print_area = f'A1:R{7 + 4*(count-1) + 2}'
        sheet.page_setup.orientation = 'landscape'
        sheet.page_setup.paperSize = sheet.PAPERSIZE_A4
        sheet.sheet_properties.pageSetUpPr.fitToPage = True
        sheet.page_setup.fitToWidth = 1
        sheet.page_setup.fitToHeight = 0 if count > 10 else 1
        sheet.print_title_rows = '1:6'
    book.remove(template)
    book.active = len(book.worksheets) - 1
    out = BytesIO()
    book.save(out)
    out.seek(0)
    return out


def pdf_font():
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    candidates = [Path(os.environ.get('WINDIR', 'C:/Windows')) / 'Fonts/arial.ttf',
                  Path('/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf'),
                  Path('/System/Library/Fonts/Supplemental/Arial.ttf')]
    for path in candidates:
        if path.is_file():
            pdfmetrics.registerFont(TTFont('DispatchFont', str(path)))
            return 'DispatchFont'
    raise ValueError('PDF için Arial veya DejaVu Sans yazı tipi bulunamadı.')


def make_reportlab_pdf(day, body):
    """Landscape A4, black-and-white table matching the supplied report."""
    from reportlab.lib import colors
    from reportlab.lib.pagesizes import A4, landscape
    from reportlab.lib.styles import ParagraphStyle
    from reportlab.platypus import SimpleDocTemplate, Table, TableStyle, Paragraph, Spacer
    font = pdf_font()
    output = BytesIO()
    doc = SimpleDocTemplate(output, pagesize=landscape(A4), leftMargin=18,
                            rightMargin=18, topMargin=20, bottomMargin=20)
    width = doc.width - 12
    fractions = (.037, .049, .215, .302, .074, .265, .058)
    widths = [width * f for f in fractions]
    style = ParagraphStyle('cell', fontName=font, fontSize=10, leading=12,
                           alignment=1, splitLongWords=True)
    def p(value):
        if value is None:
            value = ''
        elif isinstance(value, float):
            value = format(Decimal(str(value)).normalize(), 'f')
        return Paragraph(escape(str(value)).replace('\n', '<br/>'), style)
    base = [('GRID', (0,0), (-1,-1), .7, colors.black),
            ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
            ('LEFTPADDING', (0,0), (-1,-1), 3),
            ('RIGHTPADDING', (0,0), (-1,-1), 3),
            ('TOPPADDING', (0,0), (-1,-1), 5),
            ('BOTTOMPADDING', (0,0), (-1,-1), 5)]
    header = Table([[p(TITLE), p('TARİH'), p(date.fromisoformat(day).strftime('%d.%m.%Y'))]],
                   colWidths=[width*.735, width*.075, width*.19], rowHeights=[25])
    header.setStyle(TableStyle(base))
    data = [[p(x) for x in HEADERS]] + [[p(x) for x in row] for row in report_rows(body)]
    if len(data) == 1:
        data.append([p(''), p(''), p('Sevkiyat kaydı yok'), p(''), p(''), p(''), p('')])
    table = Table(data, colWidths=widths, repeatRows=1, minRowHeights=[29] + [33]*(len(data)-1))
    table.setStyle(TableStyle(base))
    doc.build([header, Spacer(1, 6), table])
    output.seek(0)
    return output


def make_pdf(day, body):
    """Prefer the existing PDF layout; fall back if ReportLab or fonts fail."""
    try:
        return make_reportlab_pdf(day, body)
    except Exception as error:
        print(f'PDF alternatif oluşturucu kullanılıyor: {error}', flush=True)
        from pdf_fallback import make_pdf as fallback
        rows = [tuple(format(Decimal(str(v)).normalize(), 'f') if isinstance(v, float) else v
                      for v in row) for row in report_rows(body)]
        return fallback(TITLE, date.fromisoformat(day).strftime('%d.%m.%Y'), HEADERS, rows)
