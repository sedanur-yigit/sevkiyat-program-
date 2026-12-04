"""Excel reports using the company's original workbook as a style template."""
from copy import copy
from datetime import date
from pathlib import Path
from openpyxl import load_workbook
from openpyxl.utils import get_column_letter
from openpyxl.styles import PatternFill

TEMPLATE = Path(__file__).with_name('excel_template.xlsx')
CURRENCIES = {'EUR': '"€" #,##0.00', 'USD': '"$" #,##0.00', 'GBP': '"£" #,##0.00'}
SUMMARY = [('J2', 'panelkg'), ('J3', 'postkg'), ('J4', 'USD'), ('J5', 'EUR'), ('J6', 'GBP'), ('J9', 'panelkg'), ('J10', 'panelUSD'), ('J11', 'panelEUR'), ('J12', 'panelGBP')]


def create_workbook():
    workbook = load_workbook(TEMPLATE)
    source = workbook.active
    source.title = "_STYLE_TEMPLATE"
    return workbook, source


def write_cell(sheet, row, column, value, source, style_cell, number_format=None):
    """Copy formatting without copying old data or stale formula references."""
    cell = sheet.cell(row, column, value)
    cell._style = copy(source[style_cell]._style)
    if isinstance(value, str):
        cell.data_type = 's'
    if number_format:
        cell.number_format = number_format
    return cell


def write_day(workbook, source, day, body, totals):
    sheet = workbook.create_sheet(date.fromisoformat(day).strftime('%d.%m.%y'))
    sheet.sheet_format = copy(source.sheet_format)
    for key, dimension in source.column_dimensions.items():
        sheet.column_dimensions[key] = copy(dimension)
    sheet.sheet_view.showGridLines = source.sheet_view.showGridLines
    sheet.sheet_view.zoomScale = source.sheet_view.zoomScale
    sheet.sheet_properties = copy(source.sheet_properties)
    sheet.page_setup = copy(source.page_setup)
    sheet.page_margins = copy(source.page_margins)
    sheet.sheet_format.defaultRowHeight = source.sheet_format.defaultRowHeight

    def put(row, column, value, reference, fmt=None):
        return write_cell(sheet, row, column, value, source, reference, fmt)

    def merged(row, first, last, value, reference):
        put(row, first, value, reference)
        sheet.merge_cells(start_row=row, start_column=first, end_row=row, end_column=last)

    for label_cell, key in SUMMARY:
        row = source[label_cell].row
        put(row, 10, source[label_cell].value, label_cell)
        put(row, 11, float(totals[key]), f'K{row}')

    sheet.column_dimensions["M"].width = 15
    for column in range(14, 24):
        sheet.column_dimensions[get_column_letter(column)].width = 12
    # Keep the KIZILKAN table in its original Excel position (M2:W4).
    for column in range(13, 24):
        ref = f'{get_column_letter(column)}2'
        put(2, column, source[ref].value, ref)
    for index, item in enumerate(body['hours'], start=3):
        put(index, 13, item['label'], f'M{index}', 'General')
        for column, value in enumerate(item['values'], start=14):
            ref = f'{get_column_letter(column)}{index}'
            put(index, column, float(value) if value != '' else None, ref, 'General')

    row = 2
    for customer in body['customers']:
        money = CURRENCIES[customer['currency']]
        sheet.row_dimensions[row].height = 18
        merged(row, 2, 6, customer['name'], 'B2')
        put(row, 7, date.fromisoformat(day), 'G2', 'dd.mm.yyyy')
        row += 1
        put(row, 2, 'UDT', 'B3')
        merged(row, 3, 5, 'ÜRÜN KODU', 'C3')
        put(row, 6, 'ÜRÜN', 'F3')
        put(row, 7, 'SEVK. MİKTAR', 'G3')
        row += 1
        start = row
        has_posts = bool(float(customer['postkg'])) or any(p['group'] == 'post' for p in customer['products'])
        put(row, 2, customer['udt'], 'B4')
        post_summary_row = None
        for group in ('panel', 'post'):
            for product in customer['products']:
                if product['group'] != group:
                    continue
                merged(row, 3, 5, product['code'], 'C4')
                put(row, 6, product['type'], 'F4')
                put(row, 7, product['qty'], 'G4')
                row += 1
            if group == 'panel':
                merged(row, 3, 4, source['C11'].value, 'C11')
                panel_row = row
                panel_cell = put(row, 5, float(customer['panelprice']), 'E11', money)
                if customer['currency'] == 'USD':
                    panel_cell.fill = PatternFill('solid', fgColor='A9D18E')
                put(row, 6, source['F11'].value, 'F11')
                put(row, 7, float(customer['panelkg']), 'G11')
                row += 1
            elif float(customer['postkg']) or any(p['group'] == 'post' for p in customer['products']):
                post_summary_row = row
                put(row, 3, None, 'C26')
                put(row, 4, None, 'D26')
                put(row, 5, None, 'E26')
                put(row, 6, source['F26'].value, 'F26')
                put(row, 7, float(customer['postkg']), 'G26')
                row += 1
        put(row, 6, source['F27'].value, 'F27')
        if not has_posts:
            # Extend the panel label and amount down to the invoice row.
            sheet.unmerge_cells(start_row=panel_row, start_column=3, end_row=panel_row, end_column=4)
            put(row, 3, None, 'C11')
            put(row, 4, None, 'C11')
            put(row, 5, None, 'E11')
            sheet.merge_cells(start_row=panel_row, start_column=3, end_row=row, end_column=4)
            sheet.merge_cells(start_row=panel_row, start_column=5, end_row=row, end_column=5)
        else:
            put(row, 3, None, 'C26')
            put(row, 4, None, 'D26')
            put(row, 5, None, 'E26')
            sheet.merge_cells(start_row=post_summary_row, start_column=3, end_row=row, end_column=5)
        invoice_cell = put(row, 7, float(customer['invoice']), 'G27', money)
        if customer['currency'] == 'USD':
            invoice_cell.fill = PatternFill('solid', fgColor='A9D18E')
        sheet.merge_cells(start_row=start, start_column=2, end_row=row, end_column=2)
        for line in range(start, row + 1):
            sheet.row_dimensions[line].height = 15.6
        row += 2
    if not body['customers']:
        merged(2, 2, 6, 'SEVKİYAT KAYDI YOK', 'B2')
        put(2, 7, date.fromisoformat(day), 'G2', 'dd.mm.yyyy')
    return sheet
