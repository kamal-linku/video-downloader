import re
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse
import json
import shutil
import threading
import webbrowser
import yt_dlp

ROOT = Path(__file__).resolve().parent
PORT = 8765
SITES = {"youtube.com", "www.youtube.com", "m.youtube.com", "youtu.be", "instagram.com", "www.instagram.com", "m.instagram.com"}
LOCK = threading.Lock()

class App(BaseHTTPRequestHandler):
    def respond(self, code, content, kind):
        self.send_response(code)
        self.send_header("Content-Type", kind)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(content)
    def json_reply(self, code, data):
        self.respond(code, json.dumps(data).encode("utf-8"), "application/json; charset=utf-8")
    def do_GET(self):
        if self.path in ("/", "/index.html"): self.respond(200, (ROOT / "index.html").read_bytes(), "text/html; charset=utf-8"); return
        self.respond(404, b"Not found", "text/plain")
    def do_POST(self):
        if self.path != "/download" or self.headers.get("Origin") != f"http://127.0.0.1:{PORT}": self.json_reply(403, {"error": "Invalid request."}); return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if not 0 < length <= 4096: raise ValueError("Invalid request size")
            data = json.loads(self.rfile.read(length))
            link = data["url"].strip()
            parsed = urlparse(link)
            if parsed.scheme not in ("http", "https") or parsed.netloc.lower() not in SITES: raise ValueError("Invalid link")
        except (ValueError, TypeError, KeyError, AttributeError):
            self.json_reply(400, {"error": "Please enter a valid YouTube or Instagram link."}); return
        if not LOCK.acquire(False): self.json_reply(409, {"error": "Another download is in progress."}); return
        try:
            folder = ROOT / "downloads"
            folder.mkdir(exist_ok=True)
            opts = {"outtmpl": str(folder / "%(title).180B [%(id)s].%(ext)s"), "windowsfilenames": True, "noplaylist": True, "quiet": True, "no_warnings": True, "format": "bestvideo+bestaudio/best" if shutil.which("ffmpeg") else "best"}
            with yt_dlp.YoutubeDL(opts) as ydl:
                info = ydl.extract_info(link, download=True)
            self.json_reply(200, {"title": info.get("title", "Video")})
        except Exception as exc:
            self.json_reply(500, {"error": "Download failed. Check the link or try a public video."})
        finally:
            LOCK.release()
if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", PORT), App)
    print(f"Open http://127.0.0.1:{PORT} (Ctrl+C to stop)")
    webbrowser.open(f"http://127.0.0.1:{PORT}")
    server.serve_forever()                