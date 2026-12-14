"""
Tests for SRT formatting, timestamp calculation, and unique path generation.
"""
import os
import tempfile
import unittest
from app.services.subtitles.srt_service import (
    SrtService,
    fmt_ts,
    parse_ts,
    read_srt,
    unique_path,
    write_srt,
)


class TestSrtService(unittest.TestCase):
    def test_fmt_ts_zero(self):
        self.assertEqual(fmt_ts(0.0), "00:00:00,000")

    def test_fmt_ts_seconds_and_millis(self):
        self.assertEqual(fmt_ts(1.5), "00:00:01,500")
        self.assertEqual(fmt_ts(59.999), "00:00:59,999")

    def test_fmt_ts_minutes(self):
        self.assertEqual(fmt_ts(65.123), "00:01:05,123")
        self.assertEqual(fmt_ts(3599.0), "00:59:59,000")

    def test_fmt_ts_hours(self):
        self.assertEqual(fmt_ts(3600.0), "01:00:00,000")
        self.assertEqual(fmt_ts(3665.456), "01:01:05,456")
        self.assertEqual(fmt_ts(7322.001), "02:02:02,001")

    def test_unique_path_non_existent(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            target = os.path.join(tmpdir, "video.en.srt")
            self.assertEqual(unique_path(target), target)

    def test_unique_path_existing(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            target = os.path.join(tmpdir, "video.en.srt")
            with open(target, "w", encoding="utf-8") as f:
                f.write("existing")

            expected_1 = os.path.join(tmpdir, "video.en.1.srt")
            self.assertEqual(unique_path(target), expected_1)

            with open(expected_1, "w", encoding="utf-8") as f:
                f.write("existing 1")

            expected_2 = os.path.join(tmpdir, "video.en.2.srt")
            self.assertEqual(unique_path(target), expected_2)

    def test_write_srt(self):
        segments = [
            {"start": 0.0, "end": 2.5, "text": " Hello world! "},
            {"start": 3.0, "end": 5.123, "text": "This is a test."},
        ]
        with tempfile.TemporaryDirectory() as tmpdir:
            out_file = os.path.join(tmpdir, "output.srt")
            result = write_srt(segments, out_file)
            # Regression check: write_srt returns None in legacy implementation
            self.assertIsNone(result)
            self.assertTrue(os.path.exists(out_file))

            with open(out_file, "r", encoding="utf-8") as f:
                content = f.read()

            expected = (
                "1\n00:00:00,000 --> 00:00:02,500\nHello world!\n\n"
                "2\n00:00:03,000 --> 00:00:05,123\nThis is a test.\n\n"
            )
            self.assertEqual(content, expected)

    def test_write_srt_regression_return_none(self):
        """Explicit regression test ensuring write_srt returns None matching subtitle_tool.py.original.bak."""
        segments = [{"start": 0.0, "end": 1.0, "text": "test"}]
        with tempfile.TemporaryDirectory() as tmpdir:
            out_file = os.path.join(tmpdir, "test.srt")
            ret_func = write_srt(segments, out_file)
            ret_service = SrtService.write(segments, out_file)
            self.assertIsNone(ret_func)
            self.assertIsNone(ret_service)

    def test_parse_ts_valid(self):
        self.assertEqual(parse_ts("00:00:00,000"), 0.0)
        self.assertEqual(parse_ts("00:00:01,500"), 1.5)
        self.assertEqual(parse_ts("00:01:05,123"), 65.123)
        self.assertEqual(parse_ts("01:00:00,000"), 3600.0)
        self.assertEqual(parse_ts("01:01:05,456"), 3665.456)
        # Dot as millisecond separator
        self.assertEqual(parse_ts("00:00:02.250"), 2.25)
        # Direct float string
        self.assertEqual(parse_ts("12.345"), 12.345)

    def test_parse_ts_invalid_raises_value_error(self):
        with self.assertRaises(ValueError):
            parse_ts("")
        with self.assertRaises(ValueError):
            parse_ts("   ")
        with self.assertRaises(ValueError):
            parse_ts("invalid")
        with self.assertRaises(ValueError):
            parse_ts("-1.5")
        with self.assertRaises(ValueError):
            parse_ts("00:65:00,000")
        with self.assertRaises(ValueError):
            parse_ts("00:00:75,000")

    def test_timestamp_strict_format_invariants(self):
        """Verifies that fmt_ts strictly produces valid HH:MM:SS,mmm with SS<60 and mmm<1000."""
        import re
        pattern = re.compile(r"^(\d{2}):(\d{2}):(\d{2}),(\d{3})$")
        test_seconds = [0.0, 0.001, 0.5, 59.999, 60.0, 61.234, 119.5, 174.3, 3599.999, 3600.0, 7254.3, 86399.0]
        for sec in test_seconds:
            formatted = fmt_ts(sec)
            m = pattern.match(formatted)
            self.assertIsNotNone(m, f"Timestamp {formatted} failed pattern matching for {sec}s")
            h, mn, s, ms = map(int, m.groups())
            self.assertLess(mn, 60, f"Minutes must be < 60 in {formatted}")
            self.assertLess(s, 60, f"Seconds must be < 60 in {formatted}")
            self.assertLess(ms, 1000, f"Milliseconds must be < 1000 in {formatted}")
        with self.assertRaises(ValueError):
            parse_ts("not-a-timestamp")
        with self.assertRaises(ValueError):
            parse_ts("-5.0")
        with self.assertRaises(ValueError):
            parse_ts("00:60:00,000")  # minutes >= 60
        with self.assertRaises(ValueError):
            parse_ts("00:00:60,000")  # seconds >= 60

    def test_read_srt(self):
        srt_content = (
            "1\n00:00:01,000 --> 00:00:04,500\nHello and welcome\n\n"
            "2\n00:00:05,200 --> 00:00:08,800\nSecond line\nWith two lines\n\n"
        )
        with tempfile.NamedTemporaryFile("w", encoding="utf-8", suffix=".srt", delete=False) as tmp:
            tmp.write(srt_content)
            tmp_path = tmp.name

        try:
            segments = read_srt(tmp_path)
            self.assertEqual(len(segments), 2)
            self.assertEqual(segments[0]["start"], 1.0)
            self.assertEqual(segments[0]["end"], 4.5)
            self.assertEqual(segments[0]["text"], "Hello and welcome")

            self.assertEqual(segments[1]["start"], 5.2)
            self.assertEqual(segments[1]["end"], 8.8)
            self.assertEqual(segments[1]["text"], "Second line\nWith two lines")

            # Test SrtService facade
            facade_segs = SrtService.read(tmp_path)
            self.assertEqual(facade_segs, segments)
            self.assertEqual(SrtService.parse_timestamp("00:01:00,000"), 60.0)
        finally:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)

    def test_service_facade_methods(self):
        self.assertEqual(SrtService.format_timestamp(10.0), "00:00:10,000")
        with tempfile.TemporaryDirectory() as tmpdir:
            path = os.path.join(tmpdir, "test.srt")
            self.assertEqual(SrtService.get_unique_path(path), path)


if __name__ == "__main__":
    unittest.main()
