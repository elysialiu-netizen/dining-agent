"""Small stdlib web server for the dining agent demo."""

from __future__ import annotations

import argparse
import json
import os
from http import HTTPStatus
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Callable, Dict

from .engine import recommend_dining_plan
from .providers.amap_map import AmapMapProvider
from .providers.errors import ProviderAPIError

ROOT = Path(__file__).resolve().parent
STATIC_DIR = ROOT / "static"


def _provider_state_from_error(error: ProviderAPIError) -> str:
    if error.code in {"10003", "10004", "10015", "10021", "10029", "20003"}:
        return "limited"
    message = error.message.lower()
    if "quota" in message or "limit" in message or "上限" in error.message:
        return "limited"
    return "failed"


def suggest_locations(payload: dict) -> dict:
    keywords = str(payload.get("keywords") or "").strip()
    city = str(payload.get("city") or "上海").strip() or "上海"
    provider = AmapMapProvider.from_env()
    if not provider.available:
        return {"status": "unconfigured", "suggestions": []}
    if not keywords:
        return {"status": "ok", "suggestions": []}

    try:
        suggestions = provider.input_tips(keywords, city=city, limit=8)
        return {"status": "ok", "suggestions": suggestions}
    except ProviderAPIError as error:
        return {
            "status": _provider_state_from_error(error),
            "suggestions": [],
            "message": error.message,
        }
    except Exception:
        return {"status": "failed", "suggestions": [], "message": "高德地点联想请求失败"}


class DiningHandler(SimpleHTTPRequestHandler):
    routes: Dict[str, Callable[[dict], dict]] = {
        "/api/recommend": recommend_dining_plan,
        "/api/location-suggest": suggest_locations,
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(STATIC_DIR), **kwargs)

    def do_GET(self) -> None:
        if self.path == "/api/health":
            self._send_json({"status": "ok"})
            return
        if self.path == "/":
            self.path = "/index.html"
        super().do_GET()

    def do_POST(self) -> None:
        handler = self.routes.get(self.path)
        if not handler:
            self.send_error(HTTPStatus.NOT_FOUND, "Unknown endpoint")
            return

        content_length = int(self.headers.get("Content-Length", 0))
        raw_body = self.rfile.read(content_length) if content_length else b"{}"
        try:
            payload = json.loads(raw_body.decode("utf-8") or "{}")
        except json.JSONDecodeError:
            self._send_json({"error": "Invalid JSON payload"}, status=HTTPStatus.BAD_REQUEST)
            return

        result = handler(payload)
        self._send_json({"data": result})

    def log_message(self, format: str, *args) -> None:  # noqa: A003
        return

    def _send_json(self, payload: dict, status: HTTPStatus = HTTPStatus.OK) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


def main() -> None:
    parser = argparse.ArgumentParser(description="Run the dining agent demo server.")
    parser.add_argument("--host", default=os.getenv("HOST", "127.0.0.1"))
    parser.add_argument("--port", default=int(os.getenv("PORT", "8010")), type=int)
    args = parser.parse_args()

    server = ThreadingHTTPServer((args.host, args.port), DiningHandler)
    print(f"Serving dining agent at http://{args.host}:{args.port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
