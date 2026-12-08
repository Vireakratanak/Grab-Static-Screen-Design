from __future__ import annotations

import json
import sqlite3
from contextlib import closing
from datetime import datetime
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import urlparse


ROOT = Path(__file__).resolve().parent
WEB_ROOT = ROOT / "web"
DATABASE = ROOT / "grab_plans.db"
SERVICES = {"Ride", "Food", "Mart", "Express"}
MAX_REQUEST_SIZE = 16_384


def connect_database(path: Path = DATABASE) -> sqlite3.Connection:
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    connection.execute(
        """
        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            service TEXT NOT NULL,
            pickup TEXT NOT NULL,
            destination TEXT NOT NULL,
            scheduled_for TEXT NOT NULL,
            created_at TEXT NOT NULL
        )
        """
    )
    return connection


def validate_booking(payload: Any) -> dict[str, str]:
    if not isinstance(payload, dict):
        raise ValueError("Booking details must be a JSON object.")

    fields = ("service", "pickup", "destination", "scheduled_for")
    values: dict[str, str] = {}
    for field in fields:
        value = payload.get(field)
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"{field.replace('_', ' ').capitalize()} is required.")
        values[field] = value.strip()

    if values["service"] not in SERVICES:
        raise ValueError("Choose a supported service.")
    if len(values["pickup"]) > 120 or len(values["destination"]) > 120:
        raise ValueError("Locations must be 120 characters or fewer.")

    try:
        scheduled = datetime.fromisoformat(values["scheduled_for"])
    except ValueError as exc:
        raise ValueError("Choose a valid date and time.") from exc
    if scheduled.tzinfo is not None:
        raise ValueError("Choose a local date and time.")
    if scheduled <= datetime.now():
        raise ValueError("Choose a time in the future.")

    values["scheduled_for"] = scheduled.isoformat(timespec="minutes")
    return values


def save_booking(path: Path, payload: Any) -> dict[str, Any]:
    booking = validate_booking(payload)
    with closing(connect_database(path)) as connection:
        with connection:
            cursor = connection.execute(
                """
                INSERT INTO bookings (service, pickup, destination, scheduled_for, created_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    booking["service"],
                    booking["pickup"],
                    booking["destination"],
                    booking["scheduled_for"],
                    datetime.now().isoformat(timespec="seconds"),
                ),
            )
            row = connection.execute(
                "SELECT * FROM bookings WHERE id = ?", (cursor.lastrowid,)
            ).fetchone()
    return dict(row)


def list_bookings(path: Path) -> list[dict[str, Any]]:
    with closing(connect_database(path)) as connection:
        rows = connection.execute(
            "SELECT * FROM bookings ORDER BY scheduled_for DESC, id DESC LIMIT 50"
        ).fetchall()
    return [dict(row) for row in rows]


class GrabPlansHandler(SimpleHTTPRequestHandler):
    def __init__(self, *args: Any, **kwargs: Any) -> None:
        super().__init__(*args, directory=str(WEB_ROOT), **kwargs)

    def send_json(self, status: int, data: Any) -> None:
        body = json.dumps(data).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        if path == "/api/bookings":
            self.send_json(200, {"bookings": list_bookings(DATABASE)})
            return
        if path.startswith("/api/"):
            self.send_json(404, {"error": "Not found."})
            return
        if path == "/":
            self.path = "/index.html"
        super().do_GET()

    def do_POST(self) -> None:
        if urlparse(self.path).path != "/api/bookings":
            self.send_json(404, {"error": "Not found."})
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self.send_json(400, {"error": "Invalid request size."})
            return
        if length <= 0 or length > MAX_REQUEST_SIZE:
            self.send_json(400, {"error": "Request must be between 1 byte and 16 KB."})
            return

        try:
            payload = json.loads(self.rfile.read(length))
            booking = save_booking(DATABASE, payload)
        except (json.JSONDecodeError, UnicodeDecodeError):
            self.send_json(400, {"error": "Request body must be valid JSON."})
            return
        except ValueError as exc:
            self.send_json(400, {"error": str(exc)})
            return

        self.send_json(201, {"booking": booking})


def main() -> None:
    connect_database().close()
    server = ThreadingHTTPServer(("127.0.0.1", 8000), GrabPlansHandler)
    print("Grab Plans is running at http://127.0.0.1:8000")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopping Grab Plans.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
