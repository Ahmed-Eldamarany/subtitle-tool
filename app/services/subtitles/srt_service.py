"""
Subtitle formatting and SRT file management service.
Preserves exact timestamp precision and file naming behavior.
"""
import os
import re
from typing import Any, Dict, List


def fmt_ts(seconds: float) -> str:
    """Format seconds into standard SRT timestamp HH:MM:SS,mmm."""
    ms = int(round(seconds * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1_000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def parse_ts(ts: str) -> float:
    """
    Parses an SRT timestamp string (HH:MM:SS,mmm or HH:MM:SS.mmm or float seconds) into float seconds.

    Raises:
        ValueError: If timestamp string format is invalid or represents negative time.
    """
    if not isinstance(ts, str):
        raise ValueError(f"Timestamp must be a string, got {type(ts).__name__}")

    ts_clean = ts.strip()
    if not ts_clean:
        raise ValueError("Timestamp string cannot be empty.")

    # Direct float/int representation check
    try:
        val = float(ts_clean)
        if val >= 0:
            return round(val, 3)
        raise ValueError(f"Negative timestamp not allowed: {ts_clean}")
    except ValueError:
        pass

    # Standard SRT timestamp: HH:MM:SS,mmm or HH:MM:SS.mmm or MM:SS,mmm
    match = re.match(r"^(?:(\d+):)?(\d{1,2}):(\d{2})[,.](\d{1,3})$", ts_clean)
    if not match:
        raise ValueError(
            f"Invalid timestamp format: '{ts_clean}'. Expected 'HH:MM:SS,mmm' (e.g. 00:01:23,450)"
        )

    hours = int(match.group(1) or 0)
    minutes = int(match.group(2))
    seconds = int(match.group(3))
    ms_str = match.group(4).ljust(3, "0")[:3]
    millis = int(ms_str)

    if minutes >= 60 or seconds >= 60:
        raise ValueError(
            f"Invalid time value in '{ts_clean}': minutes and seconds must be < 60."
        )

    total_seconds = hours * 3600.0 + minutes * 60.0 + seconds + millis / 1000.0
    return round(total_seconds, 3)


def unique_path(path: str) -> str:
    """Never overwrite an existing subtitle file; append an incrementing number instead."""
    if not os.path.exists(path):
        return path
    base, ext = os.path.splitext(path)
    i = 1
    while os.path.exists(f"{base}.{i}{ext}"):
        i += 1
    return f"{base}.{i}{ext}"


def write_srt(segments: List[Dict[str, Any]], path: str) -> None:
    """Write subtitle segments to an SRT file with UTF-8 encoding."""
    with open(path, "w", encoding="utf-8") as f:
        for i, seg in enumerate(segments, 1):
            f.write(
                f"{i}\n{fmt_ts(seg['start'])} --> {fmt_ts(seg['end'])}\n"
                f"{seg['text'].strip()}\n\n"
            )


def read_srt(path: str) -> List[Dict[str, Any]]:
    """Reads an SRT file into a list of subtitle segment dictionaries {'start': float, 'end': float, 'text': str}."""
    with open(path, "r", encoding="utf-8-sig") as f:
        content = f.read()

    blocks = re.split(r"\n\s*\n", content.strip())
    segments: List[Dict[str, Any]] = []
    for block in blocks:
        lines = [line.rstrip("\r") for line in block.strip().split("\n")]
        if len(lines) >= 3:
            time_line = lines[1]
            if "-->" in time_line:
                parts = time_line.split("-->")
                start = parse_ts(parts[0].strip())
                end = parse_ts(parts[1].strip())
                text = "\n".join(lines[2:]).strip()
                segments.append({"start": start, "end": end, "text": text})
    return segments


class SrtService:
    """Service wrapping SRT formatting, parsing, and file output."""

    @staticmethod
    def format_timestamp(seconds: float) -> str:
        return fmt_ts(seconds)

    @staticmethod
    def parse_timestamp(ts: str) -> float:
        return parse_ts(ts)

    @staticmethod
    def get_unique_path(path: str) -> str:
        return unique_path(path)

    @staticmethod
    def write(segments: List[Dict[str, Any]], path: str) -> None:
        write_srt(segments, path)

    @staticmethod
    def read(path: str) -> List[Dict[str, Any]]:
        return read_srt(path)
