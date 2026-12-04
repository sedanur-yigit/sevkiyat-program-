"""Read historical shipment blocks from the existing company XLSX layout."""
from datetime import datetime, date
from io import BytesIO
from decimal import Decimal
import re
from openpyxl import load_workbook


def text(value):
    return str(value if value is not None else '').strip()


def currency(cell):
    fmt = re.sub(r'\[\$([^]\-]*)(?:-[^]]+)?\]', r'\1', cell.number_format) + ' ' + text(cell.value)
    matches = [code for symbol, code in [('€', 'EUR'), ('$', 'USD'), ('£', 'GBP')] if symbol in fmt or code in fmt.upper()]
    if len(matches) != 1:
        raise ValueError(f'{cell.coordinate}: Para birimi belirlenemedi.')
    return matches[0]


def amount(cell):
    if cell.value is None:
        raise ValueError(f'{cell.coordinate}: Sayısal değer eksik. Formül varsa Excel’de hesaplayıp kaydedin.')
    return cell.value


def parse_workbook(data):
    workbook = load_workbook(BytesIO(data), data_only=True)
    records = {}
    for sheet in workbook:
        headers = [r for r in range(2, sheet.max_row + 1) if text(sheet.cell(r, 2).value).upper() == 'UDT']
        if not headers:
            continue
        for index, header in enumerate(headers):
            try:
                raw_date = sheet.cell(header - 1, 7).value
                if isinstance(raw_date, (datetime, date)):
                    day = raw_date.strftime('%Y-%m-%d')
                else:
                    day = next((datetime.strptime(text(raw_date), f).date().isoformat() for f in ('%d.%m.%Y', '%d.%m.%y', '%Y-%m-%d') if _matches(raw_date, f)), None)
                    if day is None:
                        raise ValueError('Tarih okunamadı.')
                customer = {'name': text(sheet.cell(header - 1, 2).value), 'udt': text(sheet.cell(header + 1, 2).value), 'products': [], 'postkg': 0, 'autoWeight': False}
                group = 'panel'
                end = headers[index + 1] - 1 if index + 1 < len(headers) else sheet.max_row + 1
                for row in range(header + 1, end):
                    code = text(sheet.cell(row, 3).value)
                    label = text(sheet.cell(row, 6).value)
                    value = sheet.cell(row, 7)
                    if label.startswith('PANEL AĞIRLIK'):
                        customer['panelkg'] = amount(value)
                        customer['panelprice'] = amount(sheet.cell(row, 5))
                        customer['currency'] = currency(sheet.cell(row, 5))
                        group = 'post'
                    elif label.startswith('DİREK AĞIRLIK'):
                        customer['postkg'] = amount(value)
                    elif label.startswith('TOPLAM FATURA'):
                        customer['invoice'] = amount(value)
                        if currency(value) != customer.get('currency'):
                            raise ValueError('Panel ve fatura para birimleri farklı.')
                        break
                    elif code or label or value.value is not None:
                        if not code or not label:
                            raise ValueError(f'{row}. satırda ürün bilgisi eksik.')
                        customer['products'].append({'code': code, 'type': label, 'qty': amount(value), 'group': group})
                if not {'panelkg', 'panelprice', 'invoice', 'currency'} <= customer.keys():
                    raise ValueError('Panel veya fatura toplamı eksik.')
                records.setdefault(day, {'customers': [], 'locked': False})['customers'].append(customer)
            except (ValueError, KeyError, TypeError) as error:
                raise ValueError(f'{sheet.title}, {header}. satır: {error}') from error
    if not records:
        raise ValueError('Dosyada uygun sevkiyat tablosu bulunamadı.')
    return records


def _matches(value, fmt):
    try:
        datetime.strptime(text(value), fmt)
        return True
    except ValueError:
        return False
