"""PlaceMate API + static server. Python 3.9+, no install needed.  Run: python server.py"""
import json, math, pathlib, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import unquote
import engine

ROOT = pathlib.Path(__file__).parent
PAGE = ROOT.parent / "frontend" / "index.html"
DB, SEED = ROOT / "data.json", ROOT / "seed.json"
LOCK = threading.Lock()
PORT = 8000

def load():
    return json.loads((DB if DB.exists() else SEED).read_text("utf8"))

def clean_company(b):
    c = {"name": str(b["name"]).strip()[:60], "role": str(b.get("role", "")).strip()[:60]}
    if not c["name"]:
        raise ValueError("Company name is required")
    for key, lo, hi in [("package",0,500),("cgpa",0,10),("backlogs",0,30),("year",2020,2040),("tenth",0,100),("inter",0,100)]:
        v = float(b.get(key) or 0)
        if not math.isfinite(v) or not lo <= v <= hi:
            raise ValueError(f"{key} must be between {lo} and {hi}")
        c[key] = int(v) if v.is_integer() else v
    return c

class Handler(BaseHTTPRequestHandler):
    def send(self, body, status=200, ctype="application/json"):
        if not isinstance(body, bytes):
            body = json.dumps(body).encode()
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def local_only(self):
        # blocks DNS-rebinding and cross-site requests to this local server
        allowed = {f"127.0.0.1:{PORT}", f"localhost:{PORT}"}
        origin = self.headers.get("Origin")
        return self.headers.get("Host") in allowed and (not origin or origin.split("//")[-1] in allowed)

    def do_GET(self):
        if not self.local_only():
            return self.send({"error": "forbidden"}, 403)
        if self.path in ("/", "/index.html"):
            return self.send(PAGE.read_bytes(), ctype="text/html; charset=utf-8")
        if self.path == "/api/data":
            return self.send(load())
        self.send({"error": "not found"}, 404)

    def do_POST(self):
        if not self.local_only():
            return self.send({"error": "forbidden"}, 403)
        try:
            size = int(self.headers.get("Content-Length", 0))
            if not 0 <= size <= 3_000_000:
                return self.send({"error": "File must be under 3 MB"}, 413)
            raw = self.rfile.read(size)
            if self.path == "/api/resume":
                text = engine.extract_text(raw, unquote(self.headers.get("X-Filename", "")))
                if not text.strip():
                    raise ValueError("No text found (scanned image resumes are not supported)")
                return self.send(engine.parse_resume(text))
            body = json.loads(raw or b"{}")
            with LOCK:
                db = load()
                if self.path == "/api/companies":
                    c = clean_company(body)
                    c["id"] = max((x["id"] for x in db["companies"]), default=0) + 1
                    db["companies"].append(c)
                    DB.write_text(json.dumps(db, indent=1), "utf8")
                    return self.send(c, 201)
                if self.path == "/api/check":
                    c = next(x for x in db["companies"] if x["id"] == body["company_id"])
                    students = db["students"] + (db["extra"] if body.get("full") else [])
                    return self.send(engine.check(students, c))
                if self.path == "/api/notify":   # simulation: logs only, sends nothing
                    print(f"[notify] simulated message to {int(body['count'])} students")
                    return self.send({"ok": True, "simulated": True})
            self.send({"error": "not found"}, 404)
        except StopIteration:
            self.send({"error": "Company not found"}, 404)
        except Exception as e:
            self.send({"error": str(e) or "Bad request"}, 400)

if __name__ == "__main__":
    import webbrowser
    srv = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    print(f"PlaceMate running at http://127.0.0.1:{PORT}  (Ctrl+C to stop)")
    threading.Timer(1, webbrowser.open, [f"http://127.0.0.1:{PORT}"]).start()
    srv.serve_forever()
