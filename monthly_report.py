"""One-page A4 landscape monthly summary, without external PDF dependencies."""
from datetime import date
from decimal import Decimal
from io import BytesIO
from pdf_fallback import pdf_text, TURKISH
from kizilkan import HEIGHTS, VARIANTS

KEYS = ('EUR', 'USD', 'GBP', 'panelkg', 'postkg', 'panelEUR', 'panelUSD', 'panelGBP', 'qty')
HEADERS = ('Tarih', 'Durum', 'Euro', 'Dolar', 'Sterlin', 'Panel kg', 'Direk kg',
           'Panel EUR', 'Panel USD', 'Panel GBP', 'Adet')
WIDTHS = (67, 48, 79, 79, 67, 74, 74, 79, 79, 67, 65)


def number(value):
    """Turkish formatting, matching the on-screen monthly summary."""
    return format(Decimal(str(value)), ',.2f').translate(str.maketrans(',.', '.,'))


def make_pdf(month_name, year, records):
    commands = ['0.35 w']
    left = (842 - sum(WIDTHS)) / 2

    def text(value, x, y, width, size=8, bold=False):
        value = str(value)
        # Conservative fit even for unusually large monetary totals.
        size = min(size, (width - 5) / max(1, len(value) * .65))
        offset = max(2, (width - len(value) * size * .51) / 2)
        commands.append(f'BT /F{2 if bold else 1} {size:.2f} Tf {x+offset:.2f} {y:.2f} Td {pdf_text(value)} Tj ET')

    def row(values, y, widths, height=13, shaded=False, bold=False):
        x = left
        for value, width in zip(values, widths):
            if shaded:
                commands.append(f'0.91 0.94 0.97 rg {x:.2f} {y-height:.2f} {width} {height} re f 0 g')
            commands.append(f'{x:.2f} {y-height:.2f} {width} {height} re S')
            text(value, x, y-height/2-2.8, width, 8, bold)
            x += width
        return y-height

    text(f'{month_name} {year} AYLIK SEVKİYAT RAPORU', left, 568, sum(WIDTHS), 16, True)
    y = row(HEADERS, 552, WIDTHS, 17, True, True)
    totals = {key: sum((Decimal(str(r['totals'][key])) for r in records), Decimal(0)) for key in KEYS}
    for record in records:
        status = 'Kilitli' if record['locked'] else 'Kayıtlı' if record['saved'] else 'Boş'
        values = [number(record['totals'][key]) if record['saved'] else '-' for key in KEYS]
        y = row([date.fromisoformat(record['day']).strftime('%d.%m.%Y'), status, *values], y, WIDTHS)
    y = row(['TOPLAM', '', *(number(totals[key]) for key in KEYS)], y, WIDTHS, 16, True, True)
    y -= 15
    text('KIZILKAN - AYLIK TOPLAM ADET', left, y, sum(WIDTHS), 10, True)
    y -= 7
    widths = (100,) + ((sum(WIDTHS)-100)/len(HEIGHTS),)*len(HEIGHTS)
    y = row(['Ürün', *HEIGHTS], y, widths, 15, True, True)
    for label in VARIANTS.values():
        values = [sum(int(item['values'][i]) for record in records for item in record['hours'] if item['label'] == label) for i in range(len(HEIGHTS))]
        y = row([label, *values], y, widths, 15)
    if y < 15:
        raise ValueError('Aylık rapor sayfaya sığmadı.')
    # Standard PDF fonts with Turkish glyph mappings; no Windows font required.
    encoding = '/Encoding << /Type /Encoding /BaseEncoding /WinAnsiEncoding /Differences [128 ' + ' '.join('/'+glyph for _, glyph in TURKISH.values()) + '] >>'
    content = '\n'.join(commands).encode('ascii')
    objects = [b'<< /Type /Catalog /Pages 2 0 R >>', b'<< /Type /Pages /Count 1 /Kids [3 0 R] >>',
               b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 842 595] /Resources << /Font << /F1 4 0 R /F2 5 0 R >> >> /Contents 6 0 R >>',
               f'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica {encoding} >>'.encode('ascii'),
               f'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold {encoding} >>'.encode('ascii'),
               b'<< /Length '+str(len(content)).encode()+b' >>\nstream\n'+content+b'\nendstream']
    output = BytesIO()
    output.write(b'%PDF-1.4\n%\xe2\xe3\xcf\xd3\n')
    offsets = []
    for i, obj in enumerate(objects, 1):
        offsets.append(output.tell())
        output.write(f'{i} 0 obj\n'.encode()+obj+b'\nendobj\n')
    xref = output.tell()
    output.write(f'xref\n0 {len(objects)+1}\n0000000000 65535 f \n'.encode())
    for offset in offsets:
        output.write(f'{offset:010d} 00000 n \n'.encode())
    output.write(f'trailer\n<< /Size {len(objects)+1} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n'.encode())
    output.seek(0)
    return output
