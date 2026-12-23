#!/usr/bin/env python3
"""Small local server for using the site on your own computer. It cannot be reached from outside (127.0.0.1 only).

  python3 asr/web/serve.py            # then open http://localhost:8765/ ; voice search alone: /asr/web/voice_search.html
  python3 asr/web/serve.py 9000       # another port

Browsers allow the microphone only on https or localhost, so opening the files directly is not enough for voice search.
"""
import http.server, os, socketserver, sys
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..'))
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 8765

class H(http.server.SimpleHTTPRequestHandler):
    extensions_map = {**http.server.SimpleHTTPRequestHandler.extensions_map, '.mjs': 'text/javascript', '.wasm': 'application/wasm', '.onnx': 'application/octet-stream'}
    def __init__(self, *a, **k): super().__init__(*a, directory=ROOT, **k)
    def do_GET(self):
        if self.path in ('/', '/index.html'):          # → home page
            self.send_response(302); self.send_header('Location', '/html/index.html'); self.end_headers(); return
        super().do_GET()
    def end_headers(self):
        # These headers let ONNX Runtime Web use several threads. They are sent only for /asr/web/,
        # because on the other pages they would block the audio from files.anupada.org.
        # Voice search on the other pages uses one thread and is a little slower.
        if self.path.startswith('/asr/web/'):
            self.send_header('Cross-Origin-Opener-Policy', 'same-origin')
            self.send_header('Cross-Origin-Embedder-Policy', 'require-corp')
        self.send_header('Cross-Origin-Resource-Policy', 'same-origin')
        self.send_header('Cache-Control', 'no-cache')     # the browser asks each time whether a file has changed
        super().end_headers()
    def log_message(self, *a): pass

socketserver.ThreadingTCPServer.allow_reuse_address = True
with socketserver.ThreadingTCPServer(('127.0.0.1', PORT), H) as s:
    print(f'http://localhost:{PORT}/  (press Ctrl+C to stop)')
    s.serve_forever()
