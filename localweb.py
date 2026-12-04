"""Small loopback-only HTTP adapter, standard library."""
import json, re, mimetypes, pathlib, threading, traceback
from auth import Sessions
from http.cookies import SimpleCookie
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlsplit, unquote, quote
request = threading.local()

def jsonify(x=None, **kw):
    return (json.dumps(x if x is not None else kw, ensure_ascii=False).encode(), 'application/json; charset=utf-8', {})

def send_file(f, as_attachment=False, download_name=None, mimetype=None):
    if hasattr(f, 'read'):
        data = f.read()
        name = download_name or 'download'
    else:
        p = pathlib.Path(f)
        data = p.read_bytes()
        name = download_name or p.name
    return (data, mimetype or __import__('mimetypes').guess_type(name)[0] or 'application/octet-stream', {'Content-Disposition': "attachment; filename*=UTF-8''" + quote(name)} if as_attachment else {})

def send_from_directory(base, name):
    return send_file(pathlib.Path(base) / name)

class Flask:

    def __init__(self, *a, **kw):
        self.routes = []

    def route(self, method, path):

        def deco(f):
            pattern = re.sub('<any\\(([^)]+)\\):(\\w+)>', lambda m: '(?P<' + m[2] + '>' + '|'.join((re.escape(s) for s in m[1].split(','))) + ')', path)
            pattern = re.sub('(?<!P)<(\\w+)>', '(?P<\\1>[^/]+)', pattern)
            self.routes.append((method, re.compile('^' + pattern + '$'), f))
            return f
        return deco

    def get(self, p):
        return self.route('GET', p)

    def put(self, p):
        return self.route('PUT', p)

    def run(self, host='127.0.0.1', port=8765, **kw):
        routes = self.routes
        sessions = Sessions()

        class Handler(BaseHTTPRequestHandler):

            def do_GET(self):
                self.handle_route('GET')

            def do_PUT(self):
                self.handle_route('PUT')

            def handle_route(self, method):
                try:
                    if self.headers.get('Host') not in (f'127.0.0.1:{port}', f'localhost:{port}'):
                        self.send_error(403)
                        return
                    if method == 'PUT' and self.headers.get('Origin') not in (None, f'http://127.0.0.1:{port}', f'http://localhost:{port}'):
                        self.send_error(403)
                        return
                    path = unquote(urlsplit(self.path).path)
                    cookie = SimpleCookie(self.headers.get('Cookie', ''))
                    token = cookie['sevkiyat_session'].value if 'sevkiyat_session' in cookie else ''
                    authenticated = sessions.valid(token)
                    if path == '/login' and method == 'GET':
                        result = send_from_directory(pathlib.Path(__file__).parent, 'login.html')
                    elif path in ('/login', '/logout') and method == 'PUT':
                        if path == '/login':
                            size = int(self.headers.get('Content-Length', '0'))
                            if not 0 < size <= 4096:
                                self.send_error(400)
                                return
                            payload = json.loads(self.rfile.read(size))
                            new_token = sessions.login(payload.get('password', ''))
                            if not new_token:
                                self.respond(jsonify(error='Şifre yanlış veya çok fazla deneme.'), 401)
                                return
                            sessions.logout(token)
                            result = jsonify(ok=True)
                            result[2]['Set-Cookie'] = f'sevkiyat_session={new_token}; Path=/; HttpOnly; SameSite=Strict'
                        else:
                            sessions.logout(token)
                            result = jsonify(ok=True)
                            result[2]['Set-Cookie'] = 'sevkiyat_session=; Path=/; Max-Age=0; HttpOnly; SameSite=Strict'
                    elif not authenticated and path != '/style.css':
                        if path == '/':
                            self.respond((b'', 'text/plain', {'Location': '/login'}), 302)
                        else:
                            self.respond(jsonify(error='Oturum açmanız gerekiyor.'), 401)
                        return
                    else:
                        result = None
                    if result is not None:
                        self.respond(result, 200)
                        return
                    for verb, pattern, f in routes:
                        match = pattern.fullmatch(path)
                        if verb == method and match:
                            if method == 'PUT':
                                size = int(self.headers.get('Content-Length', '0'))
                                if size > 10000000:
                                    self.send_error(413)
                                    return
                                request.json = json.loads(self.rfile.read(size))
                            result = f(**match.groupdict())
                            status = 200
                            if len(result) == 2:
                                result, status = result
                            self.respond(result, status)
                            return
                    self.send_error(404)
                except Exception:
                    traceback.print_exc()
                    self.send_error(500)
            def respond(self, result, status):
                data, typ, headers = result
                self.send_response(status)
                self.send_header('Content-Type', typ)
                self.send_header('Content-Length', str(len(data)))
                self.send_header('Cache-Control', 'no-store')
                self.send_header('X-Content-Type-Options', 'nosniff')
                for key, value in headers.items():
                    self.send_header(key, value)
                self.end_headers()
                self.wfile.write(data)
        print(f'Sevkiyat Pro: http://{host}:{port}', flush=True)
        HTTPServer((host, port), Handler).serve_forever()
