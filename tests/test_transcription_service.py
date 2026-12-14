"""
Tests for Faster-Whisper transcription service (mocked model, caching, cancellation, CPU optimizations).
"""
import sys
import threading
import unittest
from unittest.mock import MagicMock, patch

from app.core.config import (
    DEFAULT_BEAM_SIZE,
    DEFAULT_COMPUTE_TYPE,
    DEFAULT_CPU_THREADS,
    DEFAULT_DEVICE,
    DEFAULT_VAD_FILTER,
)
from app.services.transcription.whisper_service import WhisperService, transcribe


class TestTranscriptionService(unittest.TestCase):
    def setUp(self):
        # Reset model cache before each test
        WhisperService._model_cache.clear()

    def test_approved_cpu_optimization_defaults(self):
        """Verify the approved CPU optimization defaults: beam_size=1, cpu_threads=2, int8, VAD=True."""
        service = WhisperService()
        self.assertEqual(service.beam_size, 1)
        self.assertEqual(service.cpu_threads, 2)
        self.assertEqual(service.compute_type, "int8")
        self.assertTrue(service.vad_filter)
        self.assertEqual(DEFAULT_BEAM_SIZE, 1)
        self.assertEqual(DEFAULT_CPU_THREADS, 2)
        self.assertEqual(DEFAULT_COMPUTE_TYPE, "int8")
        self.assertTrue(DEFAULT_VAD_FILTER)

    def test_resolve_model_name_rules(self):
        """
        Verify model resolution logic:
        - Automatically select small.en only when transcription language is English.
        - Use multilingual small for Arabic and other supported languages.
        - Keep Medium available for English and multilingual.
        """
        resolve = WhisperService.resolve_model_name

        # English -> small.en
        self.assertEqual(resolve("small", "en"), "small.en")
        self.assertEqual(resolve("small", "EN"), "small.en")
        self.assertEqual(resolve("small", "english"), "small.en")
        self.assertEqual(resolve("small", "English"), "small.en")

        # Non-English / Multilingual -> small
        self.assertEqual(resolve("small", "ar"), "small")
        self.assertEqual(resolve("small", "Arabic"), "small")
        self.assertEqual(resolve("small", "fr"), "small")
        self.assertEqual(resolve("small", "es"), "small")
        self.assertEqual(resolve("small", "de"), "small")
        self.assertEqual(resolve("small", None), "small")

        # Medium preserved regardless of language
        self.assertEqual(resolve("medium", "en"), "medium")
        self.assertEqual(resolve("medium", "ar"), "medium")
        self.assertEqual(resolve("medium", None), "medium")

        # Explicit / base / tiny sizes preserved
        self.assertEqual(resolve("small.en", "en"), "small.en")
        self.assertEqual(resolve("base", "en"), "base")
        self.assertEqual(resolve("tiny", "en"), "tiny")

    def test_transcribe_with_mocked_model(self):
        mock_whisper_module = MagicMock()
        mock_model_instance = MagicMock()
        mock_whisper_module.WhisperModel.return_value = mock_model_instance

        # Mock segment generator and info object
        seg1 = MagicMock(start=0.0, end=2.0, text="Welcome to the lesson.")
        seg2 = MagicMock(start=2.0, end=4.5, text="Today we study Python.")
        mock_info = MagicMock(language="en", duration=4.5)

        mock_model_instance.transcribe.return_value = ([seg1, seg2], mock_info)

        service = WhisperService()

        with patch.dict(sys.modules, {"faster_whisper": mock_whisper_module}):
            segments, lang = service.transcribe("fake_video.mp4", "small")

            self.assertEqual(lang, "en")
            self.assertEqual(len(segments), 2)
            self.assertEqual(segments[0]["start"], 0.0)
            self.assertEqual(segments[0]["end"], 2.0)
            self.assertEqual(segments[0]["text"], "Welcome to the lesson.")
            self.assertEqual(segments[1]["start"], 2.0)
            self.assertEqual(segments[1]["end"], 4.5)
            self.assertEqual(segments[1]["text"], "Today we study Python.")

            # Verify model was initialized with approved cpu_threads=2 and int8
            mock_whisper_module.WhisperModel.assert_called_once_with(
                "small",
                device="cpu",
                compute_type="int8",
                cpu_threads=2,
            )

            # Verify transcribe called with beam_size=1 and vad_filter=True
            mock_model_instance.transcribe.assert_called_once_with(
                "fake_video.mp4",
                vad_filter=True,
                beam_size=1,
            )

    def test_transcribe_selects_small_en_when_language_is_english(self):
        mock_whisper_module = MagicMock()
        mock_model_instance = MagicMock()
        mock_whisper_module.WhisperModel.return_value = mock_model_instance

        mock_info = MagicMock(language="en", duration=2.0)
        mock_model_instance.transcribe.return_value = ([], mock_info)

        service = WhisperService()

        with patch.dict(sys.modules, {"faster_whisper": mock_whisper_module}):
            logs = []
            service.transcribe("video.mp4", "small", language="en", log=logs.append)

            # Model loaded must be small.en
            mock_whisper_module.WhisperModel.assert_called_once_with(
                "small.en",
                device="cpu",
                compute_type="int8",
                cpu_threads=2,
            )
            # Transcribe must receive language="en", beam_size=1, vad_filter=True
            mock_model_instance.transcribe.assert_called_once_with(
                "video.mp4",
                vad_filter=True,
                beam_size=1,
                language="en",
            )
            # User log must be transparent about the selection
            self.assertTrue(any("small.en" in line for line in logs))

    def test_transcribe_uses_multilingual_small_for_arabic(self):
        mock_whisper_module = MagicMock()
        mock_model_instance = MagicMock()
        mock_whisper_module.WhisperModel.return_value = mock_model_instance

        mock_info = MagicMock(language="ar", duration=2.0)
        mock_model_instance.transcribe.return_value = ([], mock_info)

        service = WhisperService()

        with patch.dict(sys.modules, {"faster_whisper": mock_whisper_module}):
            service.transcribe("video.mp4", "small", language="ar")

            mock_whisper_module.WhisperModel.assert_called_once_with(
                "small",
                device="cpu",
                compute_type="int8",
                cpu_threads=2,
            )
            mock_model_instance.transcribe.assert_called_once_with(
                "video.mp4",
                vad_filter=True,
                beam_size=1,
                language="ar",
            )

    def test_transcribe_preserves_medium_model_selection(self):
        mock_whisper_module = MagicMock()
        mock_model_instance = MagicMock()
        mock_whisper_module.WhisperModel.return_value = mock_model_instance

        mock_info = MagicMock(language="en", duration=2.0)
        mock_model_instance.transcribe.return_value = ([], mock_info)

        service = WhisperService()

        with patch.dict(sys.modules, {"faster_whisper": mock_whisper_module}):
            service.transcribe("video.mp4", "medium", language="en")

            mock_whisper_module.WhisperModel.assert_called_once_with(
                "medium",
                device="cpu",
                compute_type="int8",
                cpu_threads=2,
            )
            mock_model_instance.transcribe.assert_called_once_with(
                "video.mp4",
                vad_filter=True,
                beam_size=1,
                language="en",
            )

    def test_model_caching_behavior(self):
        mock_whisper_module = MagicMock()
        mock_model_instance = MagicMock()
        mock_whisper_module.WhisperModel.return_value = mock_model_instance

        service = WhisperService()

        with patch.dict(sys.modules, {"faster_whisper": mock_whisper_module}):
            m1 = service.get_model("tiny")
            m2 = service.get_model("tiny")

            self.assertIs(m1, m2)
            # WhisperModel constructor should only have been called once for 'tiny'
            mock_whisper_module.WhisperModel.assert_called_once()

    def test_model_caching_distinct_for_small_and_small_en(self):
        mock_whisper_module = MagicMock()
        mock_whisper_module.WhisperModel.side_effect = lambda size, **kwargs: MagicMock(name=size)

        service = WhisperService()

        with patch.dict(sys.modules, {"faster_whisper": mock_whisper_module}):
            m_small = service.get_model("small")
            m_small_en = service.get_model("small.en")

            self.assertIsNot(m_small, m_small_en)
            self.assertEqual(len(WhisperService._model_cache), 2)
            self.assertIn("small", WhisperService._model_cache)
            self.assertIn("small.en", WhisperService._model_cache)

    def test_concurrent_model_initialization_thread_safety(self):
        """Verify simultaneous requests from multiple threads cannot initialize duplicate models."""
        import concurrent.futures
        import time

        mock_whisper_module = MagicMock()
        init_call_count = 0
        init_lock = threading.Lock()

        def slow_whisper_init(*args, **kwargs):
            nonlocal init_call_count
            with init_lock:
                init_call_count += 1
            # Add small sleep to simulate model weight loading from disk
            time.sleep(0.05)
            mock_model = MagicMock()
            mock_model.name = "mock_tiny_model"
            return mock_model

        mock_whisper_module.WhisperModel.side_effect = slow_whisper_init

        service = WhisperService()

        with patch.dict(sys.modules, {"faster_whisper": mock_whisper_module}):
            # Launch 5 concurrent threads requesting the same model size
            with concurrent.futures.ThreadPoolExecutor(max_workers=5) as executor:
                futures = [executor.submit(service.get_model, "tiny") for _ in range(5)]
                results = [f.result() for f in futures]

            # All 5 threads must receive the exact same model instance
            first_model = results[0]
            for m in results:
                self.assertIs(m, first_model)

            # WhisperModel must have been initialized exactly once
            self.assertEqual(init_call_count, 1)

    def test_transcription_cancellation(self):
        mock_whisper_module = MagicMock()
        mock_model_instance = MagicMock()
        mock_whisper_module.WhisperModel.return_value = mock_model_instance

        seg1 = MagicMock(start=0.0, end=2.0, text="Part 1")
        seg2 = MagicMock(start=2.0, end=4.0, text="Part 2")
        mock_info = MagicMock(language="en", duration=4.0)

        # Simulate generator with segments
        mock_model_instance.transcribe.return_value = (iter([seg1, seg2]), mock_info)

        service = WhisperService()

        with patch.dict(sys.modules, {"faster_whisper": mock_whisper_module}):
            with self.assertRaises(InterruptedError):
                service.transcribe(
                    "video.mp4",
                    "tiny",
                    cancel_check=lambda: True,
                )

    def test_transcribe_functional_api(self):
        with patch.object(WhisperService, "transcribe", return_value=([{"text": "hi"}], "en")) as mock_t:
            segs, lang = transcribe("test.mp4", "base", language="en")
            self.assertEqual(lang, "en")
            mock_t.assert_called_once_with("test.mp4", "base", log=print, language="en")


if __name__ == "__main__":
    unittest.main()
