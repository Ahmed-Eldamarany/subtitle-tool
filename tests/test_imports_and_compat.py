"""
Tests for module imports and backward-compatible entry points.
"""
import inspect
import unittest


class TestImportsAndCompatibility(unittest.TestCase):
    def test_import_core_modules(self):
        import app.core.config as config
        import app.core.logger as logger
        import app.core.pipeline as pipeline

        self.assertTrue(hasattr(config, "COMMON_TARGETS"))
        self.assertTrue(hasattr(config, "MODEL_SIZES"))
        self.assertTrue(hasattr(logger, "get_logger"))
        self.assertTrue(hasattr(pipeline, "SubtitlePipeline"))
        self.assertTrue(hasattr(pipeline, "run"))

    def test_import_services(self):
        import app.services.subtitles.srt_service as srt_service
        import app.services.transcription.whisper_service as whisper_service
        import app.services.translation.argos_service as argos_service

        self.assertTrue(hasattr(srt_service, "SrtService"))
        self.assertTrue(hasattr(srt_service, "fmt_ts"))
        self.assertTrue(hasattr(srt_service, "unique_path"))
        self.assertTrue(hasattr(srt_service, "write_srt"))

        self.assertTrue(hasattr(whisper_service, "WhisperService"))
        self.assertTrue(hasattr(whisper_service, "transcribe"))

        self.assertTrue(hasattr(argos_service, "ArgosService"))
        self.assertTrue(hasattr(argos_service, "install_pack"))
        self.assertTrue(hasattr(argos_service, "translate_local"))

    def test_translation_package_exports_functional_translate(self):
        """The UI imports `translate` from the package and calls it with src_lang/target_lang."""
        from app.services.translation import translate

        self.assertTrue(callable(translate))
        sig = inspect.signature(translate)
        for param in ("segments", "src_lang", "target_lang", "cancel_check"):
            self.assertIn(param, sig.parameters)

    def test_import_ui_and_main(self):
        import app.main as main_mod
        import app.ui.main_window as ui_mod

        self.assertTrue(hasattr(main_mod, "main"))
        self.assertTrue(hasattr(ui_mod, "MainWindow"))
        self.assertTrue(hasattr(ui_mod, "launch_gui"))

    def test_root_facade_backward_compatibility(self):
        import subtitle_tool

        # Ensure all legacy attributes and functions exist on root subtitle_tool
        required_attributes = [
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
        for attr in required_attributes:
            self.assertTrue(
                hasattr(subtitle_tool, attr),
                f"Missing backward-compatible attribute: {attr}",
            )

        # Check call signatures match legacy expectations
        sig_fmt_ts = inspect.signature(subtitle_tool.fmt_ts)
        self.assertIn("seconds", sig_fmt_ts.parameters)

        sig_unique_path = inspect.signature(subtitle_tool.unique_path)
        self.assertIn("path", sig_unique_path.parameters)

        sig_write_srt = inspect.signature(subtitle_tool.write_srt)
        self.assertIn("segments", sig_write_srt.parameters)
        self.assertIn("path", sig_write_srt.parameters)

        sig_run = inspect.signature(subtitle_tool.run)
        self.assertIn("video_path", sig_run.parameters)
        self.assertIn("target", sig_run.parameters)
        self.assertIn("model_size", sig_run.parameters)
        self.assertIn("save_original", sig_run.parameters)


if __name__ == "__main__":
    unittest.main()
