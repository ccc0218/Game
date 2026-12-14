"""
Unified local web server for Game Studio Hub (serves Hub UI + all games under games/).
Run: python server.py (or double-click start_game_hub.bat)
"""
import http.server
import mimetypes
import os
import socketserver
import sys
import webbrowser
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent
PORT = int(os.environ.get("PORT", "8765"))

mimetypes.add_type("application/javascript", ".js")
mimetypes.add_type("model/gltf-binary", ".glb")
mimetypes.add_type("audio/wav", ".wav")
mimetypes.add_type("application/json", ".json")


class GameHubHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(ROOT_DIR), **kwargs)

    def end_headers(self):
        self.send_header("Cache-Control", "no-store, must-revalidate")
        super().end_headers()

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
