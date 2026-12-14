import http.client as http
import json, subprocess, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

UNIT = "aruaru-ime-server.service"
IDLE = 600
lock = threading.Lock()
last = time.monotonic()
active = 0
awake = True
js = Path(__file__).with_name("startup.js").read_text()

def control(action):
    subprocess.run(["/usr/bin/systemctl", action, UNIT], check=True, timeout=40)

def request(port, path, body=None, ip="unknown", timeout=12):
    con = http.HTTPConnection("127.0.0.1", port, timeout=timeout)
    try:
        con.request("GET" if body is None else "POST", path, body,
                    {"Host":"easy-web.tokyo", "X-Forwarded-For":ip})
        r = con.getresponse()
        return r.status, r.getheader("Content-Type","application/json"), r.read()
    finally:
        con.close()

def ready():
    try:
        status, _, data = request(4660, "/health", timeout=0.5)
        return status == 200 and data.startswith(b"ok")
    except (OSError, http.HTTPException):
        return False

def convert(path, body, ip):
    global active, awake, last
    with lock:
        if not ready():
            awake = True
            control("start")
            deadline = time.monotonic() + 45
            while not ready():
                if time.monotonic() >= deadline:
                    raise TimeoutError()
                time.sleep(.15)
        awake = True
        active += 1
    try:
        return request(8080, path, body, ip)
    finally:
        with lock:
            active -= 1
            last = time.monotonic()

def expire():
    global awake
    with lock:
        if awake and not active and time.monotonic() - last >= IDLE:
            control("stop")
            awake = False

def watch():
    while True:
        time.sleep(1)
        try:
            expire()
        except subprocess.SubprocessError:
            time.sleep(5)

def page(data):
    text = data.decode()
    start = text.index("const post=(p,b)=>fetch(BASE+p,")
    end = text.index("\n", start)
    text = text[:start] + js + text[end:]
    start = text.rindex("\nfetch(BASE+HEALTH).then")
    end = text.index("})();</script>", start)
    return (text[:start] + text[end:]).encode()

class Handler(BaseHTTPRequestHandler):
    timeout = 15
    def log_message(self, *args):
        pass
    def dispatch(self):
        path = self.path.partition("?")[0]
        if self.command == "GET":
            if path == "/ime/api/health":
                return 200, "text/plain", b"ready" if ready() else b"standby"
            if path in ("/ime", "/ime/"):
                code, ct, data = request(8080, "/ime")
                return code, ct, page(data) if code == 200 else data
        elif path in ("/ime/api/aruaru_ime.Ime/Key", "/ime/api/aruaru_ime.Ime/Session"):
            size = int(self.headers.get("Content-Length", "0"))
            if not 0 < size <= 4096:
                return 413, "application/json", b"{}"
            body = self.rfile.read(size)
            obj = json.loads(body)
            if not isinstance(obj, dict) or not obj.get("sid") or ("key" if path.endswith("/Key") else "op") not in obj:
                raise ValueError()
            return convert(path, body, self.headers.get("X-Forwarded-For", "unknown"))
        return 404, "text/plain", b""
    def do_GET(self):
        try:
            code, ct, data = self.dispatch()
        except (ValueError, RecursionError):
            code, ct, data = 400, "application/json", b"{}"
        except (OSError, http.HTTPException, subprocess.SubprocessError):
            code, ct, data = 503, "application/json", b"{}"
        self.send_response(code)
        self.send_header("Content-Type",ct)
        self.send_header("Content-Length",str(len(data)))
        self.send_header("Cache-Control","no-store")
        self.end_headers()
        self.wfile.write(data)
    do_POST = do_GET

if __name__ == "__main__":
    threading.Thread(target=watch, daemon=True).start()
    ThreadingHTTPServer(("127.0.0.1",14660),Handler).serve_forever()
