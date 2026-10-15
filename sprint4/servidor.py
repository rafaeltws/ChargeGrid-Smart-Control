"""servidor.py - API + dashboard (somente biblioteca padrao). Uso: python3 servidor.py  -> http://localhost:8000"""
import json, os, urllib.parse
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from assistente import responder, carregar
AQUI = os.path.dirname(os.path.abspath(__file__))

class H(SimpleHTTPRequestHandler):
    def __init__(s, *a, **k): super().__init__(*a, directory=os.path.join(AQUI, "web"), **k)
    def _json(s, obj):
        b = json.dumps(obj, ensure_ascii=False).encode(); s.send_response(200)
        s.send_header("Content-Type", "application/json; charset=utf-8"); s.send_header("Content-Length", str(len(b))); s.end_headers(); s.wfile.write(b)
    def do_GET(s):
        u = urllib.parse.urlparse(s.path)
        if u.path == "/api/dados": return s._json(carregar())
        if u.path == "/api/assistente": return s._json({"resposta": responder(urllib.parse.parse_qs(u.query).get("q", [""])[0])})
        return super().do_GET()

if __name__ == "__main__":
    print("Dashboard: http://localhost:8000"); ThreadingHTTPServer(("", 8000), H).serve_forever()
