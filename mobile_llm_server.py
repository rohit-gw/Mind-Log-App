"""
Optional Lightweight Wi-Fi LLM Bridge for MindLog Android APK
Exposes localhost Qwen2.5-0.5B-Instruct / llm_engine at http://<your-ip>:8503/api/chat
so your phone APK can use your laptop's full local neural model on the same Wi-Fi.
"""
from __future__ import annotations

import json
import os
import socket
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

sys.path.insert(0, os.path.dirname(__file__))
import llm_engine as llm


def _lan_ip() -> str:
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"


class ChatBridgeHandler(BaseHTTPRequestHandler):
    def do_POST(self) -> None:
        if self.path != "/api/chat":
            self.send_response(404)
            self.end_headers()
            return
        try:
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length).decode("utf-8")
            payload = json.loads(raw)
            msg = str(payload.get("message", "")).strip()
            history = payload.get("history") or []
            if not msg:
                raise ValueError("Empty message")
            reply = llm.get_llm_response(msg, history)
            out = json.dumps({"reply": reply}).encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(out)))
            self.end_headers()
            self.wfile.write(out)
        except Exception as exc:
            err = json.dumps({"error": str(exc)}).encode("utf-8")
            self.send_response(400)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.send_header("Content-Length", str(len(err)))
            self.end_headers()
            self.wfile.write(err)

    def log_message(self, format: str, *args) -> None:
        pass


if __name__ == "__main__":
    port = int(os.getenv("MINDLOG_API_PORT", "8503"))
    ip = _lan_ip()
    print(f"[MindLog Mobile LLM Bridge] Listening on http://{ip}:{port}/api/chat")
    print("Paste http://" + ip + f":{port} in the Android app sidebar -> AI Brain Settings.")
    ThreadingHTTPServer(("0.0.0.0", port), ChatBridgeHandler).serve_forever()
