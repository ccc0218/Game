"""
Unified local web server for Game Studio Hub (serves Hub UI + all games under games/ + /api/visitors).
Run: python server.py (or double-click start_game_hub.bat)
"""
import http.server
import json
import mimetypes
import os
import socketserver
import sys
import webbrowser
from datetime import datetime
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
VISITORS_FILE = ROOT_DIR / "hub" / "visitors_log.json"
PORT = int(os.environ.get("PORT", "8765"))

mimetypes.add_type("application/javascript", ".js")
mimetypes.add_type("model/gltf-binary", ".glb")
mimetypes.add_type("audio/wav", ".wav")
mimetypes.add_type("application/json", ".json")


def load_visitors():
    if not VISITORS_FILE.exists():
        return []
    try:
        return json.loads(VISITORS_FILE.read_text(encoding="utf-8"))
    except Exception:
        return []


def save_visitors(rows):
    VISITORS_FILE.parent.mkdir(parents=True, exist_ok=True)
    VISITORS_FILE.write_text(json.dumps(rows, ensure_ascii=False, indent=2), encoding="utf-8")


class GameHubHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT_DIR), **kwargs)

    def end_headers(self):
        path_lower = self.path.split("?")[0].lower()
        if path_lower.endswith((".glb", ".wav", ".jpg", ".jpeg", ".png")):
            self.send_header("Cache-Control", "public, max-age=86400")
        else:
            self.send_header("Cache-Control", "no-store, must-revalidate")
        super().end_headers()

    def _send_json(self, data, status=200):
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path.split("?")[0] == "/api/visitors":
            self._send_json({"ok": True, "visitors": load_visitors()})
            return
        super().do_GET()

    def do_POST(self):
        route = self.path.split("?")[0]
        if route == "/api/visitors":
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length) if length > 0 else b"{}"
            try:
                payload = json.loads(raw.decode("utf-8"))
            except Exception:
                self._send_json({"ok": False, "error": "invalid json"}, 400)
                return

            account = str(payload.get("account", "")).strip()[:64] or "訪客"
            email = str(payload.get("email", "")).strip()[:120]
            device = str(payload.get("device", "")).strip()[:64]
            last_game = str(payload.get("lastGame", "")).strip()[:64]
            now_iso = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

            rows = load_visitors()
            found = None
            for r in rows:
                if r.get("account") == account and r.get("email", "") == email:
                    found = r
                    break
            if found:
                found["visits"] = int(found.get("visits", 1)) + 1
                found["lastSeen"] = now_iso
                if device:
                    found["device"] = device
                if last_game:
                    found["lastGame"] = last_game
            else:
                rows.insert(
                    0,
                    {
                        "account": account,
                        "email": email,
                        "device": device,
                        "lastGame": last_game or "首頁瀏覽",
                        "visits": 1,
                        "firstSeen": now_iso,
                        "lastSeen": now_iso,
                    },
                )
            rows.sort(key=lambda x: x.get("lastSeen", ""), reverse=True)
            save_visitors(rows[:500])
            self._send_json({"ok": True, "visitors": rows[:500]})
            return
        if route == "/api/visitors/clear":
            save_visitors([])
            self._send_json({"ok": True, "visitors": []})
            return
        self.send_error(404)

    def log_message(self, format, *args):
        sys.stdout.write(f"[HUB] {self.address_string()} - {format % args}\n")
        sys.stdout.flush()


class ReusableTCPServer(socketserver.TCPServer):
    allow_reuse_address = True


def main():
    with ReusableTCPServer(("127.0.0.1", PORT), GameHubHandler) as httpd:
        url = f"http://127.0.0.1:{PORT}/"
        print(f"Game Studio Hub running at {url}")
        if "--open" in sys.argv:
            webbrowser.open(url)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            print("\nShutting down Game Studio Hub.")


if __name__ == "__main__":
    main()
