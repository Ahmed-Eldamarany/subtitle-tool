#!/usr/bin/env python3
"""
Subtitle Maker (fully offline) - Backward Compatible Facade
===========================================================
This file preserves 100% backward compatibility with legacy scripts,
batch files (run.bat), and direct command-line invocations.
The underlying implementation has been modularized into the 'app' package.
"""
import sys
from pathlib import Path

# Ensure project root is in sys.path for direct invocations
_ROOT = Path(__file__).resolve().parent
if str(_ROOT) not in sys.path:
    sys.path.insert(0, str(_ROOT))

from app.core.config import COMMON_TARGETS, MODEL_SIZES
from app.core.pipeline import run
from app.main import main
from app.services.subtitles.srt_service import fmt_ts, unique_path, write_srt
from app.services.transcription.whisper_service import transcribe
from app.services.translation.argos_service import install_pack, translate_local
from app.ui.main_window import launch_gui

__all__ = [
    "COMMON_TARGETS",
    "MODEL_SIZES",
    "fmt_ts",
    "unique_path",
    "write_srt",
    "transcribe",
    "install_pack",
    "translate_local",
    "run",
    "launch_gui",
    "main",
]

if __name__ == "__main__":
    main()
