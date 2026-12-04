"""Vercel endpoint: validate/import/render, never store a shipment."""
from http.server import BaseHTTPRequestHandler
import sys, pathlib, json, base64, decimal
from zipfile import BadZipFile
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / 'engine'))
import report_engine as engine
from excel_import import parse_workbook
from openpyxl.utils.exceptions import InvalidFileException


def operation(payload):
    op = payload['operation']
    if op == 'normalize':
        return engine.jsonify(body=engine.normalize(payload['body']))
    if op == 'import':
        data = base64.b64decode(payload['file'], validate=True)
        return engine.jsonify(records={day:engine.normalize(body) for day,body in parse_workbook(data).items()})
    if op == 'report':
        path = payload['path'].split('/')
        token = engine.records.set(payload['records'])
        try:
            if len(path) == 4 and path[1] == 'export': return engine.export(path[2],path[3])
            if len(path) == 4 and path[1] == 'daily-report': return engine.export_daily_report(path[2],path[3])
            if len(path) == 4 and path[1:3] == ['monthly-report','pdf']: return engine.export_monthly_pdf(path[3])
            raise ValueError('Geçersiz rapor türü.')
        finally: engine.records.reset(token)
    raise ValueError('Geçersiz işlem.')


class handler(BaseHTTPRequestHandler):
    def do_POST(self):
        try:
            size = int(self.headers.get('Content-Length', '0'))
            if not 0 < size <= 4_000_000: raise ValueError('İstek çok büyük veya boş (4 MB sınırı).')
            result = operation(json.loads(self.rfile.read(size)))
            status = 200
            if len(result) == 2: result,status=result
        except (ValueError, KeyError, TypeError, AssertionError, decimal.InvalidOperation, BadZipFile, InvalidFileException) as error:
            result,status=engine.jsonify(error=str(error) or 'Geçersiz sevkiyat verisi.'),400
        except Exception:
            result,status=engine.jsonify(error='Rapor oluşturulamadı. Verileri ve dosya boyutunu kontrol edin.'),500
        data, mime, headers = result
        self.send_response(status)
        self.send_header('Content-Type',mime)
        self.send_header('Cache-Control','no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        for key,value in headers.items(): self.send_header(key,value)
        self.end_headers()
        self.wfile.write(data)
