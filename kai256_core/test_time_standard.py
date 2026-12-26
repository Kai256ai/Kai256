import unittest
from datetime import datetime, timezone

from kai256_core.time_standard import format_utc, normalize_utc, parse_utc, utc_now


class TimeStandardTests(unittest.TestCase):
    def test_offset_is_normalized_to_utc(self):
        self.assertEqual(
            normalize_utc("2026-12-10T12:00:00+02:00"),
            "2026-12-10T10:00:00+00:00",
        )

    def test_z_is_accepted_and_stored_as_explicit_utc(self):
        self.assertEqual(
            normalize_utc("2026-12-10T10:00:00Z"),
            "2026-12-10T10:00:00+00:00",
        )

    def test_naive_timestamp_is_rejected(self):
        with self.assertRaises(ValueError):
            parse_utc("2026-12-10T10:00:00")

    def test_invalid_timestamp_is_rejected(self):
        with self.assertRaises(ValueError):
            parse_utc("not-a-time")

    def test_utc_now_is_aware_utc(self):
        parsed = parse_utc(utc_now())
        self.assertEqual(parsed.utcoffset().total_seconds(), 0)

    def test_format_rejects_naive_datetime(self):
        with self.assertRaises(ValueError):
            format_utc(datetime(2026, 12, 10, 10, 0, 0))


if __name__ == "__main__":
    unittest.main()
