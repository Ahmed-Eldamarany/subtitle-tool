"""
Tests for SubtitlePipeline coordinator.
"""
import os
import tempfile
import unittest
from unittest.mock import MagicMock

from app.core.pipeline import SubtitlePipeline, run


class TestSubtitlePipeline(unittest.TestCase):
    def test_pipeline_missing_file_raises_error(self):
        pipeline = SubtitlePipeline()
        with self.assertRaises(FileNotFoundError):
            pipeline.run("non_existent_file_path.mp4", "ar", "small")

    def test_pipeline_no_speech_detected(self):
        with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as tmp:
            tmp_video = tmp.name

        try:
            mock_whisper = MagicMock()
            mock_whisper.transcribe.return_value = ([], "en")

            pipeline = SubtitlePipeline(whisper_service=mock_whisper)
            result = pipeline.run(tmp_video, "ar", "small")

            self.assertIsNone(result)
        finally:
            if os.path.exists(tmp_video):
                os.remove(tmp_video)

    def test_pipeline_target_equals_source(self):
        with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as tmp:
            tmp_video = tmp.name

        try:
            mock_whisper = MagicMock()
            mock_whisper.transcribe.return_value = (
                [{"start": 0.0, "end": 2.0, "text": "English text"}],
                "en",
            )
            mock_srt = MagicMock()
            mock_srt.get_unique_path.return_value = tmp_video + ".en.srt"

            pipeline = SubtitlePipeline(whisper_service=mock_whisper, srt_service=mock_srt)
            result = pipeline.run(tmp_video, "en", "small", save_original=True)

            self.assertIsNone(result)
            mock_srt.write.assert_called_once()  # Original subtitle still written
        finally:
            if os.path.exists(tmp_video):
                os.remove(tmp_video)

    def test_pipeline_full_workflow(self):
        with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as tmp:
            tmp_video = tmp.name

        try:
            mock_whisper = MagicMock()
            mock_whisper.transcribe.return_value = (
                [{"start": 0.0, "end": 2.0, "text": "Hello"}],
                "en",
            )

            mock_argos = MagicMock()
            mock_argos.translate.return_value = [
                {"start": 0.0, "end": 2.0, "text": "مرحبا"}
            ]

            mock_srt = MagicMock()
            expected_orig = tmp_video + ".en.srt"
            expected_out = tmp_video + ".ar.srt"
            mock_srt.get_unique_path.side_effect = [expected_orig, expected_out]
            mock_srt.write.side_effect = lambda segs, path: path

            pipeline = SubtitlePipeline(
                whisper_service=mock_whisper,
                argos_service=mock_argos,
                srt_service=mock_srt,
            )

            result = pipeline.run(tmp_video, "ar", "small", save_original=True)

            self.assertEqual(result, expected_out)
            mock_whisper.transcribe.assert_called_once()
            mock_argos.translate.assert_called_once()
            self.assertEqual(mock_srt.write.call_count, 2)
        finally:
            if os.path.exists(tmp_video):
                os.remove(tmp_video)

    def test_pipeline_cancellation(self):
        with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as tmp:
            tmp_video = tmp.name

        try:
            mock_whisper = MagicMock()
            mock_whisper.transcribe.return_value = (
                [{"start": 0.0, "end": 2.0, "text": "Hello"}],
                "en",
            )

            pipeline = SubtitlePipeline(whisper_service=mock_whisper)
            pipeline.cancel()
            self.assertTrue(pipeline.is_cancelled())

            result = pipeline.run(tmp_video, "ar", "small")
            self.assertIsNone(result)
        finally:
            if os.path.exists(tmp_video):
                os.remove(tmp_video)

    def test_pipeline_reuse_after_cancellation_with_reset(self):
        """Verify pipeline can be reused after cancellation by explicitly calling reset_cancellation()."""
        with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as tmp:
            tmp_video = tmp.name

        try:
            mock_whisper = MagicMock()
            mock_whisper.transcribe.return_value = (
                [{"start": 0.0, "end": 2.0, "text": "Hello"}],
                "en",
            )
            mock_argos = MagicMock()
            mock_argos.translate.return_value = [
                {"start": 0.0, "end": 2.0, "text": "مرحبا"}
            ]
            mock_srt = MagicMock()
            mock_srt.get_unique_path.side_effect = ["orig.srt", "out.srt"]

            pipeline = SubtitlePipeline(
                whisper_service=mock_whisper,
                argos_service=mock_argos,
                srt_service=mock_srt,
            )

            # 1. Trigger cancellation
            pipeline.cancel()
            self.assertTrue(pipeline.is_cancelled())
            result1 = pipeline.run(tmp_video, "ar", "small")
            self.assertIsNone(result1)

            # 2. Reset cancellation for new run
            pipeline.reset_cancellation()
            self.assertFalse(pipeline.is_cancelled())

            # 3. Subsequent run succeeds
            result2 = pipeline.run(tmp_video, "ar", "small")
            self.assertEqual(result2, "out.srt")
        finally:
            if os.path.exists(tmp_video):
                os.remove(tmp_video)

    def test_pipeline_source_lang_propagation(self):
        """Verify source_lang is passed down to whisper_service.transcribe."""
        with tempfile.NamedTemporaryFile(suffix=".mp4", delete=False) as tmp:
            tmp_video = tmp.name

        try:
            mock_whisper = MagicMock()
            mock_whisper.transcribe.return_value = (
                [{"start": 0.0, "end": 2.0, "text": "Hello"}],
                "en",
            )
            mock_argos = MagicMock()
            mock_argos.translate.return_value = [{"start": 0.0, "end": 2.0, "text": "مرحبا"}]
            mock_srt = MagicMock()
            mock_srt.get_unique_path.side_effect = ["orig.srt", "out.srt"]

            pipeline = SubtitlePipeline(
                whisper_service=mock_whisper,
                argos_service=mock_argos,
                srt_service=mock_srt,
            )

            pipeline.run(tmp_video, "ar", "small", source_lang="en")

            mock_whisper.transcribe.assert_called_once_with(
                tmp_video,
                "small",
                log=unittest.mock.ANY,
                cancel_check=unittest.mock.ANY,
                language="en",
            )
        finally:
            if os.path.exists(tmp_video):
                os.remove(tmp_video)


if __name__ == "__main__":
    unittest.main()
