from localweb import Flask, request, jsonify, send_file, send_from_directory
import sqlite3, json, calendar, io, datetime, decimal, pathlib, threading, webbrowser
import catalog
import daily_report
from weights import total_weight
from kizilkan import HEIGHTS, VARIANTS
from kizilkan import calculate
from excel_export import create_workbook, write_day, write_cell
from openpyxl.utils import get_column_letter
BASE = pathlib.Path(__file__).resolve().parent
DATA = BASE / 'data'
DATA.mkdir(exist_ok=True)
(DATA / 'backups').mkdir(exist_ok=True)
app = Flask(__name__, static_folder=None)

def db():
    c = sqlite3.connect(DATA / 'sevkiyat.db', timeout=15)
    c.row_factory = sqlite3.Row
    return c
with db() as c:
    c.executescript('CREATE TABLE IF NOT EXISTS days(day TEXT PRIMARY KEY, body TEXT NOT NULL, rev INTEGER NOT NULL); CREATE TABLE IF NOT EXISTS history(id INTEGER PRIMARY KEY, day TEXT, body TEXT, created TEXT DEFAULT CURRENT_TIMESTAMP);')

with db() as c:
    catalog.initialize(c, BASE / "sample.json")

@app.get("/api/catalog")
def get_catalog():
    with db() as c:
        return jsonify(catalog.read(c))

@app.put("/api/catalog")
def put_catalog():
    try:
        p = request.json
        with db() as c:
            result = catalog.update(c, p["kind"], p["name"], p["active"])
        backup()
        return jsonify(result)
    except (ValueError, KeyError, TypeError):
        return jsonify(error="Geçersiz liste kaydı"), 400

MONTH_NAMES = ('OCAK', 'ŞUBAT', 'MART', 'NİSAN', 'MAYIS', 'HAZİRAN',
               'TEMMUZ', 'AĞUSTOS', 'EYLÜL', 'EKİM', 'KASIM', 'ARALIK')


def valid_day(s):
    return datetime.date.fromisoformat(s).isoformat() == s

def number(x):
    d = decimal.Decimal(str(x or 0).replace(',', '.'))
    assert d.is_finite() and 0 <= d <= 10 ** 12
    return d

def normalize(b):
    assert isinstance(b, dict)
    result = {'locked': bool(b.get('locked')), 'customers': [], 'hours': []}
    for a in b.get('customers', []):
        k = {f: str(a.get(f, '')).strip() for f in ('name', 'udt', 'currency')}
        assert k['name'] and k['currency'] in ('EUR', 'USD', 'GBP')
        for f in ('panelkg', 'postkg', 'panelprice', 'invoice'):
            k[f] = str(number(a.get(f)))
        assert number(k['panelprice']) <= number(k['invoice'])
        k['products'] = []
        for r in a.get('products', []):
            if not any((str(r.get(f, '')).strip() for f in ('code', 'type', 'qty'))):
                continue
            q = number(r.get('qty'))
            assert q == q.to_integral_value() and q > 0 and str(r.get('code', '')).strip() and str(r.get('type', '')).strip()
            k['products'].append({'code': str(r['code']).strip(), 'type': str(r['type']).strip(), 'qty': int(q), 'group': 'post' if r.get('group') == 'post' else 'panel'})
        if a.get('autoWeight') and 'BETAFENCE' in k['name'].upper():
            k['autoWeight'] = True
            k['panelkg'] = str(total_weight(k['products']))
        result['customers'].append(k)
    result['legacy_hours'] = b.get('legacy_hours', [])
    result['hours'] = calculate(result['customers'])
    return result
HOUR_LABELS = ('6x5x6', '8x6x8')

def fixed_hours(body):
    """Map old asterisk labels to fixed labels; preserve other legacy rows."""
    calculated = calculate(body.get('customers', []))
    extras = list(body.get('legacy_hours', []))
    if body.get('hours') and body['hours'] != calculated:
        for row in body['hours']:
            if row not in extras:
                extras.append(row)
    return {**body, 'hours': calculated, 'legacy_hours': extras}

EMPTY = {'locked': False, 'customers': [], 'hours': []}

def get(c, d):
    r = c.execute('SELECT body,rev FROM days WHERE day=?', (d,)).fetchone()
    return (fixed_hours(json.loads(r['body'])), r['rev']) if r else (fixed_hours(EMPTY), 0)

def totals(b):
    t = {k: decimal.Decimal(0) for k in ['EUR', 'USD', 'GBP', 'panelkg', 'postkg', 'panelEUR', 'panelUSD', 'panelGBP', 'qty']}
    for a in b['customers']:
        for k in ('panelkg', 'postkg'):
            t[k] += number(a[k])
        t[a['currency']] += number(a['invoice'])
        t['panel' + a['currency']] += number(a['panelprice'])
        t['qty'] += sum((r['qty'] for r in a['products']))
    return t

def backup():
    p = DATA / 'backups' / ('sevkiyat_' + datetime.date.today().isoformat() + '.db')
    src = db()
    dst = sqlite3.connect(p)
    src.backup(dst)
    dst.close()
    src.close()

@app.get('/')
def home():
    return send_from_directory(BASE, 'index.html')

@app.get('/<any(style.css,script.js):f>')
def static(f):
    return send_from_directory(BASE, f)

@app.get('/api/day/<d>')
def day(d):
    if not valid_day(d):
        return (jsonify(error='Geçersiz tarih'), 400)
    with db() as c:
        b, r = get(c, d)
    return jsonify(body=b, rev=r)

@app.put('/api/day/<d>')
def save(d):
    try:
        assert valid_day(d)
        p = request.json
        b = normalize(p['body'])
        with db() as c:
            c.execute('BEGIN IMMEDIATE')
            old, rev = get(c, d)
            if p['rev'] != rev:
                return (jsonify(error='Kayıt başka bir oturumda değişti. Sayfayı yenileyin.'), 409)
            if old['locked'] and b != {**old, 'locked': False}:
                return (jsonify(error='Önce günün kilidini açın.'), 409)
            if rev:
                c.execute('INSERT INTO history(day,body) VALUES(?,?)', (d, json.dumps(old, ensure_ascii=False)))
            for kind, names in p.get('newCatalog', {}).items():
                for name in names:
                    catalog.update(c, kind, name, True)
            for customer in b['customers']:
                c.execute('INSERT OR IGNORE INTO catalog(kind,name) VALUES (?,?)', ('customers', customer['name']))
                for product in customer['products']:
                    c.execute('INSERT OR IGNORE INTO catalog(kind,name) VALUES (?,?)', ('products', product['type']))
            c.execute('INSERT INTO days VALUES(?,?,?) ON CONFLICT(day) DO UPDATE SET body=excluded.body,rev=excluded.rev', (d, json.dumps(b, ensure_ascii=False), rev + 1))
        backup()
        return jsonify(rev=rev + 1, body=b)
    except ValueError as error:
        return jsonify(error=str(error)), 400
    except (AssertionError, KeyError, TypeError, decimal.InvalidOperation):
        return (jsonify(error='Müşteri, ürün kodu, ürün adı, pozitif tam sayı miktar ve geçerli tutarları kontrol edin. Panel tutarı faturayı aşamaz.'), 400)

@app.put('/api/import-excel')
def import_excel():
    """Validate all imported days before writing; never overwrite existing days."""
    import base64
    from excel_import import parse_workbook
    from zipfile import BadZipFile
    from openpyxl.utils.exceptions import InvalidFileException
    try:
        records = parse_workbook(base64.b64decode(request.json['file'], validate=True))
        validated = {}
        for day, body in records.items():
            try:
                validated[day] = normalize(body)
            except (AssertionError, ValueError, KeyError, TypeError, decimal.InvalidOperation) as error:
                raise ValueError(f'{day}: Geçersiz sevkiyat verisi; dosya aktarılmadı.') from error
        imported, skipped = [], []
        with db() as connection:
            connection.execute('BEGIN IMMEDIATE')
            for day, body in sorted(validated.items()):
                if get(connection, day)[1]:
                    skipped.append(day)
                    continue
                for customer in body['customers']:
                    connection.execute('INSERT OR IGNORE INTO catalog(kind,name) VALUES (?,?)', ('customers', customer['name']))
                    for product in customer['products']:
                        connection.execute('INSERT OR IGNORE INTO catalog(kind,name) VALUES (?,?)', ('products', product['type']))
                connection.execute('INSERT INTO days VALUES(?,?,?)', (day, json.dumps(body, ensure_ascii=False), 1))
                imported.append(day)
        if imported:
            backup()
        return jsonify(imported=imported, skipped=skipped, loads=sum(len(validated[d]['customers']) for d in imported))
    except (ValueError, KeyError, TypeError, BadZipFile, InvalidFileException, OSError) as error:
        return jsonify(error=str(error)), 400


@app.get('/api/month/<m>')
def month(m):
    y, mo = map(int, m.split('-'))
    n = calendar.monthrange(y, mo)[1]
    with db() as c:
        out = []
        for i in range(1, n + 1):
            d = f'{m}-{i:02}'
            b, r = get(c, d)
            out.append({'day': d, 'saved': bool(r), 'locked': b['locked'], 'hours': b['hours'], 'totals': {k: str(v) for k, v in totals(b).items()}})
    return jsonify(out)

@app.get('/api/history/<d>')
def history(d):
    with db() as c:
        return jsonify([dict(r) for r in c.execute('SELECT id,created,body FROM history WHERE day=? ORDER BY id DESC LIMIT 100', (d,))])

@app.get('/api/backup')
def download_backup():
    backup()
    return send_file(DATA / 'backups' / ('sevkiyat_' + datetime.date.today().isoformat() + '.db'), as_attachment=True)

@app.get('/export/<kind>/<value>')
def export(kind, value):
    if kind not in ('day', 'through', 'month'):
        return (jsonify(error='Geçersiz rapor türü'), 400)
    w, source = create_workbook()
    with db() as c:
        if kind == 'day':
            dates = [value]
        elif kind == 'through':
            selected = datetime.date.fromisoformat(value)
            dates = [selected.replace(day=i).isoformat() for i in range(1, selected.day + 1)]
        else:
            y, m = map(int, value.split('-'))
            dates = [f'{value}-{i:02}' for i in range(1, calendar.monthrange(y, m)[1] + 1)]
        keys = ['EUR', 'USD', 'GBP', 'panelkg', 'postkg', 'panelEUR', 'panelUSD', 'panelGBP', 'qty']
        records = [(d, get(c, d)[0]) for d in dates]
        if kind == 'month':
            summary = w.create_sheet('AYLIK ÖZET')
            headers = ['TARİH', 'EURO', 'DOLAR', 'STERLİN', 'PANEL KG', 'DİREK KG', 'PANEL EUR', 'PANEL USD', 'PANEL GBP', 'MİKTAR']
            for col, title in enumerate(headers, 1):
                write_cell(summary, 1, col, title, source, 'B3')
                summary.column_dimensions[get_column_letter(col)].width = 19
            alltot = dict.fromkeys(keys, decimal.Decimal(0))
            for row, (d, body) in enumerate(records, 2):
                t = totals(body)
                write_cell(summary, row, 1, datetime.date.fromisoformat(d), source, 'G2', 'dd.mm.yyyy')
                for col, key in enumerate(keys, 2):
                    write_cell(summary, row, col, float(t[key]), source, 'G4', '#,##0.00')
                    alltot[key] += t[key]
            row = len(records) + 2
            write_cell(summary, row, 1, 'TOPLAM', source, 'B3')
            for col, key in enumerate(keys, 2):
                write_cell(summary, row, col, float(alltot[key]), source, 'G27', '#,##0.00')
            row += 3
            write_cell(summary, row, 1, 'KIZILKAN AYLIK TOPLAM', source, 'M2')
            for col, height in enumerate(HEIGHTS, 2):
                write_cell(summary, row, col, int(height), source, 'N2')
                summary.column_dimensions[get_column_letter(col)].width = 19
            summary.column_dimensions['A'].width = 30
            for index, variant in enumerate(VARIANTS.values()):
                write_cell(summary, row + index + 1, 1, variant, source, 'M3')
                for col in range(len(HEIGHTS)):
                    quantity = sum(body['hours'][index]['values'][col] for _, body in records)
                    write_cell(summary, row + index + 1, col + 2, quantity, source, 'N3', '#,##0')
        for d, body in records:
            write_day(w, source, d, body, totals(body))
    w.remove(source)
    w.active = len(w.worksheets) - 1 if kind == 'through' else 0
    date_name = datetime.date.fromisoformat(value).strftime('%d.%m.%Y') if kind != 'month' else datetime.datetime.strptime(value, '%Y-%m').strftime('%m.%Y')
    name = date_name + {'day': ' SEVKIYAT.xlsx', 'through': ' TARIHINE KADAR SEVKIYAT.xlsx', 'month': ' AYLIK SEVKIYAT.xlsx'}[kind]
    if kind in ('day', 'through'):
        selected = datetime.date.fromisoformat(value)
        name = f'{MONTH_NAMES[selected.month - 1]} SEVKIYAT {selected.year} KIZILKANLI.xlsx'
    out = io.BytesIO()
    w.save(out)
    out.seek(0)
    return send_file(out, download_name=name, as_attachment=True, mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet')
@app.get('/monthly-report/pdf/<value>')
def export_monthly_pdf(value):
    from monthly_report import make_pdf
    try:
        selected = datetime.date.fromisoformat(value + '-01')
        if selected.strftime('%Y-%m') != value:
            raise ValueError('Geçersiz ay.')
        records = []
        with db() as connection:
            for day_number in range(1, calendar.monthrange(selected.year, selected.month)[1] + 1):
                day = selected.replace(day=day_number).isoformat()
                body, revision = get(connection, day)
                records.append({'day': day, 'saved': bool(revision), 'locked': body['locked'],
                                'totals': totals(body), 'hours': body['hours']})
        month_name = MONTH_NAMES[selected.month - 1]
        output = make_pdf(month_name, selected.year, records)
        return send_file(output, as_attachment=True,
                         download_name=f'AYLIK SEVKİYAT RAPORU- {month_name} - {selected.year}.pdf',
                         mimetype='application/pdf')
    except ValueError as error:
        return jsonify(error=str(error)), 400


@app.get('/daily-report/<kind>/<value>')
def export_daily_report(kind, value):
    try:
        if kind not in ('xlsx', 'pdf') or not valid_day(value):
            raise ValueError('Geçersiz rapor türü veya tarih.')
        selected = datetime.date.fromisoformat(value)
        with db() as connection:
            if kind == 'xlsx':
                dates = [selected.replace(day=i).isoformat() for i in range(1, selected.day + 1)]
                records = [(day, get(connection, day)[0]) for day in dates]
                output = daily_report.make_excel(records)
            else:
                output = daily_report.make_pdf(value, get(connection, value)[0])
        name = f'GÜNLÜK SEVKİYAT RAPORU- {MONTH_NAMES[selected.month - 1]} - {selected.year}.{kind}'
        mime = 'application/pdf' if kind == 'pdf' else 'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
        return send_file(output, as_attachment=True, download_name=name, mimetype=mime)
    except ValueError as error:
        return jsonify(error=str(error)), 400

if __name__ == '__main__':
    threading.Timer(1, lambda: webbrowser.open('http://127.0.0.1:8765')).start()
    app.run(host='127.0.0.1', port=8765, debug=False)
