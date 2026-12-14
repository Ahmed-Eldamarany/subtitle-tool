"""
Main entry point for Subtitle Maker.
Supports both graphical interface and command-line execution.
"""
import argparse
import sys

from app.core.config import DEFAULT_MODEL_SIZE, DEFAULT_TARGET_LANG, MODEL_SIZES
from app.core.logger import get_logger, setup_logging
from app.core.pipeline import run
from app.ui.main_window import launch_gui

logger = get_logger("main")


def main() -> None:
    """CLI and GUI dispatcher."""
    setup_logging()

    ap = argparse.ArgumentParser(
        description="Create translated subtitles for a video, fully offline."
    )
    ap.add_argument(
        "--video",
        help="Path to the video/audio file (omit for the windowed app)",
    )
    ap.add_argument(
        "--target",
        default=DEFAULT_TARGET_LANG,
        help="Subtitle language code, e.g. ar, en, fr",
    )
    ap.add_argument(
        "--model",
        default=DEFAULT_MODEL_SIZE,
        choices=MODEL_SIZES,
        help="Speech model size",
    )
    ap.add_argument(
        "--no-original",
        action="store_true",
        help="Do not save original-language subs",
    )
    args = ap.parse_args()

    if not args.video:
        logger.info("Launching desktop graphical user interface.")
        launch_gui()
        return

    logger.info("Executing via CLI: video=%s, target=%s, model=%s", args.video, args.target, args.model)
    try:
        run(
            video_path=args.video,
            target=args.target,
            model_size=args.model,
            save_original=not args.no_original,
        )
    except Exception as e:
        logger.exception("CLI execution failed: %s", e)
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
