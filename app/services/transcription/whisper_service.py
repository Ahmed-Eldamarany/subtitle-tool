"""
Transcription service wrapping Faster-Whisper.
Preserves exact ASR behavior, VAD filtering, and language detection.
Implements model caching to avoid redundant model reloads.
"""
import threading
from typing import Any, Callable, Dict, List, Optional, Tuple

from app.core.config import (
    DEFAULT_BEAM_SIZE,
    DEFAULT_COMPUTE_TYPE,
    DEFAULT_CPU_THREADS,
    DEFAULT_DEVICE,
    DEFAULT_VAD_FILTER,
)
from app.core.logger import get_logger

logger = get_logger("transcription")


class WhisperService:
    """Manages Faster-Whisper model lifecycle and audio transcription with thread-safe caching."""

    _model_cache: Dict[str, Any] = {}
    _cache_lock: threading.Lock = threading.Lock()

    def __init__(self):
        self.device = DEFAULT_DEVICE
        self.compute_type = DEFAULT_COMPUTE_TYPE
        self.beam_size = DEFAULT_BEAM_SIZE
        self.cpu_threads = DEFAULT_CPU_THREADS
        self.vad_filter = DEFAULT_VAD_FILTER

    @staticmethod
    def resolve_model_name(model_size: str, language: Optional[str] = None) -> str:
        """
        Resolves the Whisper model name based on requested model size and transcription language.

        Rules:
        - Automatically selects 'small.en' only when the requested model size is 'small'
          and the transcription language is English ('en' or 'english', case-insensitive).
        - Uses multilingual 'small' for Arabic and all other languages, or when language is unspecified.
        - Preserves 'medium', 'base', 'tiny' or explicit model names unchanged.
        - Keeps language selection transparent and does not alter the language code.
        """
        if not model_size:
            model_size = "small"

        norm_size = model_size.strip().lower()
        norm_lang = language.strip().lower() if language else None

        if norm_size == "small" and norm_lang in ("en", "english"):
            return "small.en"

        return model_size

    def get_model(self, model_size: str, log: Callable[[str], None] = print) -> Any:
        """
        Retrieves a cached WhisperModel or instantiates and caches a new one in a thread-safe manner.
        Guarantees that simultaneous requests for the same model size do not initialize duplicate models.
        """
        if model_size in self._model_cache:
            log(f"Using cached speech model '{model_size}'...")
            logger.info("Reusing cached WhisperModel(%s)", model_size)
            return self._model_cache[model_size]

        with self._cache_lock:
            # Re-check under lock in case another thread initialized it while waiting
            if model_size in self._model_cache:
                log(f"Using cached speech model '{model_size}'...")
                logger.info("Reusing cached WhisperModel(%s) [acquired after lock]", model_size)
                return self._model_cache[model_size]

            from faster_whisper import WhisperModel

            log(f"Loading speech model '{model_size}' (downloaded once, then cached)...")
            logger.info(
                "Loading WhisperModel(%s, device=%s, compute_type=%s, cpu_threads=%s)",
                model_size,
                self.device,
                self.compute_type,
                self.cpu_threads,
            )
            model = WhisperModel(
                model_size,
                device=self.device,
                compute_type=self.compute_type,
                cpu_threads=self.cpu_threads,
            )
            self._model_cache[model_size] = model
            return model

    def transcribe(
        self,
        video_path: str,
        model_size: str,
        log: Callable[[str], None] = print,
        cancel_check: Optional[Callable[[], bool]] = None,
        language: Optional[str] = None,
    ) -> Tuple[List[Dict[str, Any]], str]:
        """
        Transcribes the speech in a media file.
        Returns:
            Tuple of (segments, detected_language)
            where segments is a list of {'start': float, 'end': float, 'text': str}
        """
        effective_model = self.resolve_model_name(model_size, language)
        if effective_model != model_size:
            log(f"Selected English-optimized model '{effective_model}' for English transcription.")
            logger.info(
                "Resolved model_size '%s' to '%s' for language '%s'",
                model_size,
                effective_model,
                language,
            )
        else:
            logger.info("Using model_size '%s' for language '%s'", effective_model, language)

        logger.info("Starting transcription for media: %s with model: %s", video_path, effective_model)
        model = self.get_model(effective_model, log)

        log("Listening to the video and transcribing...")
        transcribe_kwargs: Dict[str, Any] = {
            "vad_filter": self.vad_filter,
            "beam_size": self.beam_size,
        }
        if language:
            transcribe_kwargs["language"] = language

        segments_gen, info = model.transcribe(
            video_path,
            **transcribe_kwargs,
        )

        detected_lang = info.language
        log(f"Detected spoken language: {detected_lang}")
        logger.info("Detected spoken language: %s (duration: %s)", detected_lang, info.duration)

        out: List[Dict[str, Any]] = []
        total = info.duration or 0
        last_pct = -10

        for seg in segments_gen:
            if cancel_check and cancel_check():
                logger.info("Transcription cancelled by user.")
                raise InterruptedError("Transcription was cancelled.")

            out.append({"start": seg.start, "end": seg.end, "text": seg.text})
            if total:
                pct = int(min(seg.end / total, 1.0) * 100)
                if pct >= last_pct + 10:
                    last_pct = pct
                    log(f"  transcription {pct}%")

        log(f"Transcribed {len(out)} subtitle lines.")
        logger.info("Transcription completed: %d segments generated.", len(out))
        return out, detected_lang


_default_service = WhisperService()


def transcribe(
    video_path: str,
    model_size: str,
    log: Callable[[str], None] = print,
    language: Optional[str] = None,
) -> Tuple[List[Dict[str, Any]], str]:
    """Backward-compatible functional API for transcription."""
    return _default_service.transcribe(video_path, model_size, log=log, language=language)
