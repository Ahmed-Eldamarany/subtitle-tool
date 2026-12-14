"""
Pipeline coordinator for Subtitle Maker.
Coordinates transcription, translation, and subtitle generation with cancellation support.
"""
import os
import threading
from typing import Callable, Optional

from app.core.logger import get_logger
from app.services.subtitles.srt_service import SrtService
from app.services.transcription.whisper_service import WhisperService
from app.services.translation.argos_service import ArgosService

logger = get_logger("pipeline")


class SubtitlePipeline:
    """Orchestrates end-to-end subtitle generation process."""

    def __init__(
        self,
        whisper_service: Optional[WhisperService] = None,
        argos_service: Optional[ArgosService] = None,
        srt_service: Optional[SrtService] = None,
    ):
        self.whisper_service = whisper_service or WhisperService()
        self.argos_service = argos_service or ArgosService()
        self.srt_service = srt_service or SrtService()
        self._cancel_event = threading.Event()

    def cancel(self) -> None:
        """Signals the pipeline to stop execution at the next safe boundary."""
        logger.info("Cancellation requested.")
        self._cancel_event.set()

    def is_cancelled(self) -> bool:
        """Checks whether cancellation has been requested."""
        return self._cancel_event.is_set()

    def reset_cancellation(self) -> None:
        """
        Resets the cancellation flag.

        Lifecycle Documentation:
        When reusing a SubtitlePipeline instance across multiple runs,
        reset_cancellation() must be called explicitly before initiating a new run
        if a prior run was cancelled. Otherwise, the pipeline detects the pre-existing
        cancellation token and immediately aborts before executing.
        """
        self._cancel_event.clear()

    def run(
        self,
        video_path: str,
        target: str,
        model_size: str,
        save_original: bool = True,
        log: Callable[[str], None] = print,
        source_lang: Optional[str] = None,
    ) -> Optional[str]:
        """
        Executes transcription, optional original SRT saving, translation, and translated SRT saving.

        Returns:
            The path of the created translated subtitle file, or None if cancelled / no speech /
            no translation needed.

        Cancellation:
            The transcription and translation services signal a user cancel by raising
            InterruptedError. It is caught here and converted into a normal cancelled result
            (cancellation state kept set, "Process cancelled." reported, None returned) so the
            UI shows a cancellation instead of an error dialog.
        """
        if self.is_cancelled():
            logger.info("Pipeline cancelled before execution started.")
            log("Process cancelled.")
            return None

        logger.info(
            "Pipeline started: video=%s, target=%s, model=%s, save_original=%s, source_lang=%s",
            video_path,
            target,
            model_size,
            save_original,
            source_lang,
        )

        if not os.path.exists(video_path):
            error_msg = f"Video file not found: {video_path}"
            logger.error(error_msg)
            raise FileNotFoundError(error_msg)

        try:
            return self._execute(
                video_path, target, model_size, save_original, log, source_lang
            )
        except InterruptedError:
            # A service signalled cancellation. Make the cancelled state explicit and return a
            # cancelled result instead of letting InterruptedError reach the UI as an error.
            self._cancel_event.set()
            logger.info("Pipeline cancelled: worker interrupted by cancellation request.")
            log("Process cancelled.")
            return None

    def _execute(
        self,
        video_path: str,
        target: str,
        model_size: str,
        save_original: bool,
        log: Callable[[str], None],
        source_lang: Optional[str],
    ) -> Optional[str]:
        """Runs the transcription/translation stages; raises InterruptedError when cancelled."""
        # 1. Transcribe
        segments, source = self.whisper_service.transcribe(
            video_path,
            model_size,
            log=log,
            cancel_check=self.is_cancelled,
            language=source_lang,
        )

        if self.is_cancelled():
            logger.info("Pipeline cancelled after transcription.")
            log("Process cancelled.")
            return None

        if not segments:
            log("No speech detected in this video.")
            logger.warning("No speech detected in %s", video_path)
            return None

        base, _ = os.path.splitext(video_path)

        # 2. Save original subtitles if requested
        if save_original:
            orig_path = self.srt_service.get_unique_path(f"{base}.{source}.srt")
            self.srt_service.write([dict(s) for s in segments], orig_path)
            log(f"Saved original subtitles: {orig_path}")
            logger.info("Saved original subtitles: %s", orig_path)

        # 3. Check if target matches source
        if target == source:
            log("Target language matches the video, nothing to translate.")
            logger.info("Target matches source (%s); skipping translation.", source)
            return None

        if self.is_cancelled():
            logger.info("Pipeline cancelled before translation.")
            log("Process cancelled.")
            return None

        # 4. Translate segments
        translated_segments = self.argos_service.translate(
            segments,
            source,
            target,
            log=log,
            cancel_check=self.is_cancelled,
        )

        if self.is_cancelled():
            logger.info("Pipeline cancelled during/after translation.")
            log("Process cancelled.")
            return None

        # 5. Save translated subtitles
        out_path = self.srt_service.get_unique_path(f"{base}.{target}.srt")
        self.srt_service.write(translated_segments, out_path)
        log(f"Done! Subtitle file: {out_path}")
        logger.info("Successfully completed pipeline: %s", out_path)
        return out_path


def run(
    video_path: str,
    target: str,
    model_size: str,
    save_original: bool = True,
    log: Callable[[str], None] = print,
    source_lang: Optional[str] = None,
) -> Optional[str]:
    """Backward-compatible functional API for running the pipeline."""
    pipeline = SubtitlePipeline()
    return pipeline.run(
        video_path=video_path,
        target=target,
        model_size=model_size,
        save_original=save_original,
        log=log,
        source_lang=source_lang,
    )
