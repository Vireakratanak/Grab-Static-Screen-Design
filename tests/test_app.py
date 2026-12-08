import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path

from app import list_bookings, save_booking, validate_booking


def booking_payload(**overrides):
    payload = {
        "service": "Ride",
        "pickup": "Home",
        "destination": "Airport",
        "scheduled_for": (datetime.now() + timedelta(days=1)).isoformat(timespec="minutes"),
    }
    payload.update(overrides)
    return payload


class BookingTests(unittest.TestCase):
    def test_saves_and_lists_booking(self):
        with tempfile.TemporaryDirectory() as directory:
            database = Path(directory) / "plans.db"
            saved = save_booking(database, booking_payload())

            self.assertEqual(saved["pickup"], "Home")
            self.assertEqual(saved["destination"], "Airport")
            self.assertEqual([saved["id"]], [item["id"] for item in list_bookings(database)])

    def test_rejects_missing_destination(self):
        with self.assertRaisesRegex(ValueError, "Destination is required"):
            validate_booking(booking_payload(destination=" "))

    def test_rejects_past_schedule(self):
        past = (datetime.now() - timedelta(days=1)).isoformat(timespec="minutes")
        with self.assertRaisesRegex(ValueError, "time in the future"):
            validate_booking(booking_payload(scheduled_for=past))

    def test_rejects_unknown_service(self):
        with self.assertRaisesRegex(ValueError, "supported service"):
            validate_booking(booking_payload(service="Teleport"))

    def test_rejects_timezone_qualified_schedule(self):
        future = (datetime.now() + timedelta(days=1)).isoformat(timespec="minutes") + "+00:00"
        with self.assertRaisesRegex(ValueError, "local date and time"):
            validate_booking(booking_payload(scheduled_for=future))


if __name__ == "__main__":
    unittest.main()
