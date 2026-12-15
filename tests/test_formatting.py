from __future__ import annotations

import unittest

from post_tracer_api_client.models import Platform
from post_tracer_ui.formatting import (
    format_compact,
    format_delta,
    format_number,
    platform_text,
    short_id,
    truncate,
)


class FormattingTests(unittest.TestCase):
    def test_format_number(self) -> None:
        self.assertEqual(format_number(None), "—")
        self.assertEqual(format_number(0), "0")
        self.assertEqual(format_number(1234567), "1,234,567")

    def test_format_compact(self) -> None:
        self.assertEqual(format_compact(None), "—")
        self.assertEqual(format_compact(9999), "9,999")
        self.assertEqual(format_compact(10000), "10.0K")
        self.assertEqual(format_compact(1500000), "1.5M")
        self.assertEqual(format_compact(2000000000), "2.0B")

    def test_format_delta(self) -> None:
        positive = format_delta(1234)
        negative = format_delta(-5)
        zero = format_delta(0)
        missing = format_delta(None)
        self.assertEqual(positive.plain, "+1,234")
        self.assertEqual(negative.plain, "-5")
        self.assertEqual(zero.plain, "0")
        self.assertEqual(missing.plain, "—")

    def test_platform_text(self) -> None:
        self.assertEqual(platform_text(Platform.TIKTOK).plain, "TikTok")
        self.assertEqual(platform_text(Platform.YOUTUBE).plain, "YouTube")
        self.assertEqual(platform_text(Platform.X).plain, "X")

    def test_short_id_and_truncate(self) -> None:
        self.assertEqual(
            short_id("12345678-1234-1234-1234-123456789abc"),
            "12345678",
        )
        self.assertEqual(truncate("short", 10), "short")
        self.assertEqual(truncate("a long string", 6), "a lon…")


if __name__ == "__main__":
    unittest.main()
