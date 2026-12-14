"""
Application configuration and default settings.
"""
from pathlib import Path
from typing import List, Tuple

APP_NAME: str = "Subtitle Maker"
APP_VERSION: str = "1.0.0"

# Project root directory
PROJECT_ROOT: Path = Path(__file__).resolve().parent.parent.parent
LOG_FILE_PATH: Path = PROJECT_ROOT / "app.log"

# Supported target languages: (Display Name, ISO Code)
COMMON_TARGETS: List[Tuple[str, str]] = [
    ("Arabic", "ar"),
    ("English", "en"),
    ("French", "fr"),
    ("German", "de"),
    ("Spanish", "es"),
    ("Turkish", "tr"),
    ("Italian", "it"),
    ("Portuguese", "pt"),
    ("Russian", "ru"),
    ("Chinese", "zh"),
]

# Speech model sizes: bigger = more accurate, slower, more RAM.
# tiny ~1 GB RAM, base ~1-2 GB, small ~2-4 GB, medium ~5+ GB.
MODEL_SIZES: List[str] = ["tiny", "base", "small", "medium"]

# Default settings matching legacy application
DEFAULT_TARGET_LANG: str = "ar"
DEFAULT_TARGET_DISPLAY: str = "Arabic (ar)"
DEFAULT_MODEL_SIZE: str = "small"
DEFAULT_SAVE_ORIGINAL: bool = True

# ASR Engine settings
DEFAULT_DEVICE: str = "cpu"
DEFAULT_COMPUTE_TYPE: str = "int8"
DEFAULT_BEAM_SIZE: int = 1
DEFAULT_CPU_THREADS: int = 2
DEFAULT_VAD_FILTER: bool = True
