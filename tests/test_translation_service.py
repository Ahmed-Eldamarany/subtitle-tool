"""
Tests for Argos Translation Service (direct and pivot translation, cancellation).
"""
import logging
import sys
import unittest
from unittest.mock import MagicMock, patch

from app.services.translation.argos_service import ArgosService, install_pack, translate_local


class TestTranslationService(unittest.TestCase):
    def test_install_pack_already_installed(self):
        mock_argos = MagicMock()
        mock_argos_pkg = MagicMock()
        mock_argos_trans = MagicMock()
        mock_argos.package = mock_argos_pkg
        mock_argos.translate = mock_argos_trans

        # Mock installed language with matching translation_from
        mock_translation = MagicMock()
        mock_translation.to_lang.code = "ar"
        mock_lang = MagicMock()
        mock_lang.code = "en"
        mock_lang.translations_from = [mock_translation]

        mock_argos_trans.get_installed_languages.return_value = [mock_lang]

        with patch.dict(
            sys.modules,
            {
                "argostranslate": mock_argos,
                "argostranslate.package": mock_argos_pkg,
                "argostranslate.translate": mock_argos_trans,
            },
        ):
            self.assertTrue(install_pack("en", "ar"))
            # Package update should not be called if already installed
            mock_argos_pkg.update_package_index.assert_not_called()

    def test_install_pack_downloads_when_missing(self):
        mock_argos = MagicMock()
        mock_argos_pkg = MagicMock()
        mock_argos_trans = MagicMock()
        mock_argos.package = mock_argos_pkg
        mock_argos.translate = mock_argos_trans

        mock_argos_trans.get_installed_languages.return_value = []

        mock_available_pkg = MagicMock()
        mock_available_pkg.from_code = "en"
        mock_available_pkg.to_code = "ar"
        mock_available_pkg.download.return_value = "/tmp/fake_pack.argosmodel"
        mock_argos_pkg.get_available_packages.return_value = [mock_available_pkg]

        with patch.dict(
            sys.modules,
            {
                "argostranslate": mock_argos,
                "argostranslate.package": mock_argos_pkg,
                "argostranslate.translate": mock_argos_trans,
            },
        ):
            self.assertTrue(install_pack("en", "ar"))
            mock_argos_pkg.update_package_index.assert_called_once()
            mock_available_pkg.download.assert_called_once()
            mock_argos_pkg.install_from_path.assert_called_once_with("/tmp/fake_pack.argosmodel")

    def test_translate_local_direct(self):
        mock_argos = MagicMock()
        mock_argos_pkg = MagicMock()
        mock_argos_trans = MagicMock()
        mock_argos.package = mock_argos_pkg
        mock_argos.translate = mock_argos_trans

        mock_translation = MagicMock()
        mock_translation.to_lang.code = "ar"
        mock_lang = MagicMock()
        mock_lang.code = "en"
        mock_lang.translations_from = [mock_translation]
        mock_argos_trans.get_installed_languages.return_value = [mock_lang]

        mock_argos_trans.translate.side_effect = lambda text, s, t: f"[AR:{text}]"
        mock_tr_model = MagicMock()
        mock_tr_model.translate.side_effect = lambda text: f"[AR:{text}]"
        mock_argos_trans.get_translation_from_codes.return_value = mock_tr_model

        segments = [
            {"start": 0.0, "end": 2.0, "text": "Hello"},
            {"start": 2.0, "end": 4.0, "text": "World"},
        ]

        with patch.dict(
            sys.modules,
            {
                "argostranslate": mock_argos,
                "argostranslate.package": mock_argos_pkg,
                "argostranslate.translate": mock_argos_trans,
            },
        ):
            translated = translate_local(segments, "en", "ar")
            self.assertEqual(len(translated), 2)
            self.assertEqual(translated[0]["text"], "[AR:Hello]")
            self.assertEqual(translated[1]["text"], "[AR:World]")
            # Regression check: translate_local returns the exact same list instance (list identity)
            self.assertIs(translated, segments)

    def test_translate_local_regression_list_identity(self):
        """Explicit regression test ensuring translate_local preserves list identity."""
        mock_argos = MagicMock()
        mock_argos_trans = MagicMock()
        mock_argos.translate = mock_argos_trans
        mock_tr_model = MagicMock()
        mock_tr_model.translate.side_effect = lambda text: f"translated_{text}"
        mock_argos_trans.get_translation_from_codes.return_value = mock_tr_model

        segments = [{"start": 0.0, "end": 1.0, "text": "sample"}]
        with patch("app.services.translation.argos_service.install_pack", return_value=True):
            with patch.dict(
                sys.modules,
                {
                    "argostranslate": mock_argos,
                    "argostranslate.translate": mock_argos_trans,
                },
            ):
                result = translate_local(segments, "en", "ar")
                self.assertIs(result, segments)
                self.assertEqual(result[0]["text"], "translated_sample")
                self.assertEqual(segments[0]["text"], "translated_sample")

    def test_translate_local_pivot_through_english(self):
        mock_argos = MagicMock()
        mock_argos_trans = MagicMock()
        mock_argos.translate = mock_argos_trans

        def mock_get_translation(s, t):
            m = MagicMock()
            m.translate.side_effect = lambda text: f"[{s}->{t}:{text}]"
            return m

        mock_argos_trans.get_translation_from_codes.side_effect = mock_get_translation

        segments = [{"start": 0.0, "end": 2.0, "text": "Bonjour"}]

        with patch(
            "app.services.translation.argos_service.install_pack",
            side_effect=lambda s, t, log=print: (s, t) in [("fr", "en"), ("en", "ar")],
        ):
            with patch.dict(
                sys.modules,
                {
                    "argostranslate": mock_argos,
                    "argostranslate.translate": mock_argos_trans,
                },
            ):
                translated = translate_local(segments, "fr", "ar")
                self.assertEqual(translated[0]["text"], "[en->ar:[fr->en:Bonjour]]")

    def test_translate_local_cancellation(self):
        """Verify cancellation genuinely interrupts midway across multiple segments."""
        mock_argos = MagicMock()
        mock_argos_trans = MagicMock()
        mock_argos.translate = mock_argos_trans
        mock_tr_model = MagicMock()

        call_count = 0

        def mock_translate(text):
            nonlocal call_count
            call_count += 1
            return f"translated_{text}"

        mock_tr_model.translate.side_effect = mock_translate
        mock_argos_trans.get_translation_from_codes.return_value = mock_tr_model

        segments = [
            {"start": 0.0, "end": 2.0, "text": "Segment 1"},
            {"start": 2.0, "end": 4.0, "text": "Segment 2"},
            {"start": 4.0, "end": 6.0, "text": "Segment 3"},
        ]

        # Trigger cancellation before segment 2 (after segment 1 finishes)
        def cancel_after_first():
            return call_count >= 1

        with patch("app.services.translation.argos_service.install_pack", return_value=True):
            with patch.dict(
                sys.modules,
                {
                    "argostranslate": mock_argos,
                    "argostranslate.translate": mock_argos_trans,
                },
            ):
                with self.assertRaises(InterruptedError):
                    translate_local(segments, "en", "ar", cancel_check=cancel_after_first)

        # Verify only segment 1 was processed and segments 2 and 3 remain untouched
        self.assertEqual(call_count, 1)
        self.assertEqual(segments[0]["text"], "translated_Segment 1")
        self.assertEqual(segments[1]["text"], "Segment 2")
        self.assertEqual(segments[2]["text"], "Segment 3")

    def test_translate_preserves_timestamps_and_boundaries(self):
        """Verify segment boundaries, counts, and timestamps remain completely untouched."""
        mock_argos = MagicMock()
        mock_argos_trans = MagicMock()
        mock_argos.translate = mock_argos_trans
        mock_tr_model = MagicMock()
        mock_tr_model.translate.side_effect = lambda text: f"translated_{text}"
        mock_argos_trans.get_translation_from_codes.return_value = mock_tr_model

        segments = [
            {"start": 1.25, "end": 3.75, "text": "Segment 1"},
            {"start": 4.00, "end": 7.50, "text": "Segment 2"},
            {"start": 8.10, "end": 12.30, "text": "Segment 3"},
        ]
        with patch("app.services.translation.argos_service.install_pack", return_value=True):
            with patch.dict(
                sys.modules,
                {
                    "argostranslate": mock_argos,
                    "argostranslate.translate": mock_argos_trans,
                },
            ):
                result = translate_local(segments, "en", "ar")
                self.assertEqual(len(result), 3)
                self.assertEqual(result[0]["start"], 1.25)
                self.assertEqual(result[0]["end"], 3.75)
                self.assertEqual(result[1]["start"], 4.00)
                self.assertEqual(result[1]["end"], 7.50)
                self.assertEqual(result[2]["start"], 8.10)
                self.assertEqual(result[2]["end"], 12.30)
                self.assertEqual(result[0]["text"], "translated_Segment 1")
                self.assertEqual(result[1]["text"], "translated_Segment 2")
                self.assertEqual(result[2]["text"], "translated_Segment 3")

    def test_translate_handles_empty_and_whitespace_segments(self):
        """Verify empty and whitespace segments are handled safely without calling model."""
        mock_argos = MagicMock()
        mock_argos_trans = MagicMock()
        mock_argos.translate = mock_argos_trans
        mock_tr_model = MagicMock()
        mock_tr_model.translate.side_effect = lambda text: f"translated_{text}"
        mock_argos_trans.get_translation_from_codes.return_value = mock_tr_model

        segments = [
            {"start": 0.0, "end": 1.0, "text": ""},
            {"start": 1.0, "end": 2.0, "text": "   "},
            {"start": 2.0, "end": 3.0, "text": "Valid"},
        ]
        with patch("app.services.translation.argos_service.install_pack", return_value=True):
            with patch.dict(
                sys.modules,
                {
                    "argostranslate": mock_argos,
                    "argostranslate.translate": mock_argos_trans,
                },
            ):
                result = translate_local(segments, "en", "ar")
                self.assertEqual(result[0]["text"], "")
                self.assertEqual(result[1]["text"], "")
                self.assertEqual(result[2]["text"], "translated_Valid")
                # Model translate should only have been called once for the valid segment
                self.assertEqual(mock_tr_model.translate.call_count, 1)

    def test_translate_missing_translation_model_raises_error(self):
        """Verify RuntimeError is raised when get_translation_from_codes returns None."""
        mock_argos = MagicMock()
        mock_argos_trans = MagicMock()
        mock_argos.translate = mock_argos_trans
        mock_argos_trans.get_translation_from_codes.return_value = None

        segments = [{"start": 0.0, "end": 1.0, "text": "Hello"}]
        with patch("app.services.translation.argos_service.install_pack", return_value=True):
            with patch.dict(
                sys.modules,
                {
                    "argostranslate": mock_argos,
                    "argostranslate.translate": mock_argos_trans,
                },
            ):
                with self.assertRaises(RuntimeError):
                    translate_local(segments, "en", "ar")

    def test_logging_configuration_remains_unchanged(self):
        """Explicit regression test ensuring global logger levels remain untouched before, DURING, and after translation."""
        mock_argos = MagicMock()
        mock_argos_trans = MagicMock()
        mock_argos.translate = mock_argos_trans
        mock_tr_model = MagicMock()

        # Configure specific test log levels on global loggers
        argos_logger = logging.getLogger("argostranslate")
        utils_logger = logging.getLogger("argostranslate.utils")
        stanza_logger = logging.getLogger("stanza")

        initial_argos_level = argos_logger.level
        initial_utils_level = utils_logger.level
        initial_stanza_level = stanza_logger.level

        try:
            argos_logger.setLevel(logging.INFO)
            utils_logger.setLevel(logging.DEBUG)
            stanza_logger.setLevel(logging.INFO)

            observed_levels_during = []
            call_count = 0

            def mock_translate(text):
                nonlocal call_count
                call_count += 1
                # Inspect and record logger levels WHILE translation is actively running
                observed_levels_during.append({
                    "argos": argos_logger.level,
                    "utils": utils_logger.level,
                    "stanza": stanza_logger.level,
                })
                return f"translated_{text}"

            mock_tr_model.translate.side_effect = mock_translate
            mock_argos_trans.get_translation_from_codes.return_value = mock_tr_model

            segments = [
                {"start": 0.0, "end": 1.0, "text": "First"},
                {"start": 1.0, "end": 2.0, "text": "Second"},
                {"start": 2.0, "end": 3.0, "text": "Third"},
            ]

            with patch("app.services.translation.argos_service.install_pack", return_value=True):
                with patch.dict(
                    sys.modules,
                    {
                        "argostranslate": mock_argos,
                        "argostranslate.translate": mock_argos_trans,
                    },
                ):
                    result = translate_local(segments, "en", "ar")

            # 1. Verify logger levels remained untouched DURING active translation calls
            self.assertEqual(len(observed_levels_during), 3)
            for obs in observed_levels_during:
                self.assertEqual(obs["argos"], logging.INFO)
                self.assertEqual(obs["utils"], logging.DEBUG)
                self.assertEqual(obs["stanza"], logging.INFO)

            # 2. Verify logger levels remain untouched AFTER normal completion
            self.assertEqual(argos_logger.level, logging.INFO)
            self.assertEqual(utils_logger.level, logging.DEBUG)
            self.assertEqual(stanza_logger.level, logging.INFO)

            # 3. Verify logger levels during and after midway cancellation across at least 3 segments
            observed_cancelled_during = []
            cancel_call_count = 0

            def mock_translate_cancel(text):
                nonlocal cancel_call_count
                cancel_call_count += 1
                observed_cancelled_during.append({
                    "argos": argos_logger.level,
                    "utils": utils_logger.level,
                    "stanza": stanza_logger.level,
                })
                return f"translated_{text}"

            mock_tr_model.translate.side_effect = mock_translate_cancel

            segments_to_cancel = [
                {"start": 0.0, "end": 1.0, "text": "Seg1"},
                {"start": 1.0, "end": 2.0, "text": "Seg2"},
                {"start": 2.0, "end": 3.0, "text": "Seg3"},
            ]

            # Trigger cancellation before segment 2 (after segment 1 finishes)
            with patch("app.services.translation.argos_service.install_pack", return_value=True):
                with patch.dict(
                    sys.modules,
                    {
                        "argostranslate": mock_argos,
                        "argostranslate.translate": mock_argos_trans,
                    },
                ):
                    with self.assertRaises(InterruptedError):
                        translate_local(
                            segments_to_cancel,
                            "en",
                            "ar",
                            cancel_check=lambda: cancel_call_count >= 1,
                        )

            # Verify logger levels remained untouched DURING active translation in cancelled run
            self.assertEqual(len(observed_cancelled_during), 1)
            self.assertEqual(observed_cancelled_during[0]["argos"], logging.INFO)
            self.assertEqual(observed_cancelled_during[0]["utils"], logging.DEBUG)
            self.assertEqual(observed_cancelled_during[0]["stanza"], logging.INFO)

            # Verify logger levels remain untouched AFTER cancellation
            self.assertEqual(argos_logger.level, logging.INFO)
            self.assertEqual(utils_logger.level, logging.DEBUG)
            self.assertEqual(stanza_logger.level, logging.INFO)

            # Verify only expected segments were processed
            self.assertEqual(segments_to_cancel[0]["text"], "translated_Seg1")
            self.assertEqual(segments_to_cancel[1]["text"], "Seg2")
            self.assertEqual(segments_to_cancel[2]["text"], "Seg3")
        finally:
            # Restore previous test environment levels
            argos_logger.setLevel(initial_argos_level)
            utils_logger.setLevel(initial_utils_level)
            stanza_logger.setLevel(initial_stanza_level)

    def test_service_facade(self):
        with patch("app.services.translation.argos_service.install_pack", return_value=True) as mock_install:
            self.assertTrue(ArgosService.ensure_pack("en", "fr"))
            mock_install.assert_called_once()


if __name__ == "__main__":
    unittest.main()
