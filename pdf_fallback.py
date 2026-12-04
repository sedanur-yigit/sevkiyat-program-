"""Dependency-free, paginated A4 landscape dispatch PDF for local Windows use."""
from io import BytesIO
import textwrap

# PDF standard Helvetica with explicit Turkish glyph mappings.
TURKISH = {'Ğ': (128, 'Gbreve'), 'ğ': (129, 'gbreve'), 'İ': (130, 'Idotaccent'),
           'ı': (131, 'dotlessi'), 'Ş': (132, 'Scedilla'), 'ş': (133, 'scedilla')}


def pdf_text(value):
    data = bytearray()
    for char in str(value):
        if char in TURKISH:
            data.append(TURKISH[char][0])
        else:
            data.extend(char.encode('cp1252', errors='replace'))
    return '<' + data.hex() + '>'


def make_pdf(title, day, headers, rows):
    objects = [b'', b'']
    def add(value):
        objects.append(value.encode('ascii') if isinstance(value, str) else value)
        return len(objects)
    differences = ' '.join('/' + glyph for _, glyph in TURKISH.values())
    font = add('<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding << /Type /Encoding /BaseEncoding /WinAnsiEncoding /Differences [128 ' + differences + '] >> >>')
    pages = []
    widths = [29, 49, 170, 230, 58, 210, 59]
    left, top = 18, 575
    def text(commands, value, x, y, width, size=10):
        # Conservative approximate centering for standard Helvetica.
        offset = max(3, (width - len(str(value)) * size * .49) / 2)
        commands.append(f'BT /F1 {size} Tf {x+offset:.2f} {y:.2f} Td {pdf_text(value)} Tj ET')
    def row(commands, values, y, minimum=33):
        lines = []
        for value, width in zip(values, widths):
            parts = str('' if value is None else value).splitlines() or ['']
            lines.append([line for part in parts for line in (textwrap.wrap(part, max(1, int((width-8)/6.0))) or [''])])
        height = max(minimum, max(map(len, lines))*12+10)
        if y-height < 18:
            return None
        x = left
        for group, width in zip(lines, widths):
            commands.append(f'{x} {y-height} {width} {height} re S')
            for i, line in enumerate(group):
                text(commands, line, x, y-height/2+(len(group)-1)*6-3-i*12, width)
            x += width
        return y-height-4
    def start():
        commands = ['0.7 w']
        x = left
        for value, width in [(title,590), ('TARİH',65), (day,150)]:
            commands.append(f'{x} {top-25} {width} 25 re S')
            text(commands,value,x,top-16,width,11)
            x += width
        return commands, row(commands, headers, top-31, 29)
    def finish(commands):
        content = '\n'.join(commands).encode('ascii')
        stream = add(b'<< /Length '+str(len(content)).encode()+b' >>\nstream\n'+content+b'\nendstream')
        pages.append(add(f'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 842 595] /Resources << /Font << /F1 {font} 0 R >> >> /Contents {stream} 0 R >>'))
    commands, y = start()
    for values in rows or [('', '', 'Sevkiyat kaydı yok', '', '', '', '')]:
        next_y = row(commands, values, y)
        if next_y is None:
            finish(commands)
            commands, y = start()
            next_y = row(commands, values, y)
            if next_y is None:
                raise ValueError('Bir yükleme satırı PDF sayfasına sığmıyor.')
        y = next_y
    finish(commands)
    objects[0] = b'<< /Type /Catalog /Pages 2 0 R >>'
    objects[1] = ('<< /Type /Pages /Count %d /Kids [%s] >>' % (len(pages), ' '.join(f'{p} 0 R' for p in pages))).encode()
    output = BytesIO(b'%PDF-1.4\n%\xe2\xe3\xcf\xd3\n')
    output.seek(0, 2)
    offsets = [0]
    for i, obj in enumerate(objects, 1):
        offsets.append(output.tell())
        output.write(f'{i} 0 obj\n'.encode()+obj+b'\nendobj\n')
    xref = output.tell()
    output.write(f'xref\n0 {len(offsets)}\n0000000000 65535 f \n'.encode())
    for offset in offsets[1:]:
        output.write(f'{offset:010d} 00000 n \n'.encode())
    output.write(f'trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n'.encode())
    output.seek(0)
    return output
