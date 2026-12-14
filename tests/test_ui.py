"""
Unit tests for Subtitle Maker desktop UI (MainWindow).
Tests state transitions, control locking, progress parsing, cancellation, and window lifecycle.
"""
import os
import sys
import threading
import tkinter as tk
import unittest
from unittest.mock import MagicMock, patch

from app.ui.main_window import MainWindow, launch_gui


class TestMainWindowUI(unittest.TestCase):
    def setUp(self):
        self.root = tk.Tk()
        self.root.withdraw()
        self.app = MainWindow(root=self.root)

    def tearDown(self):
        try:
            self.root.destroy()
        except Exception:
            pass

    def test_ui_initial_state(self):
        """Verify initial window dimensions, minimum size, and button states."""
        self.assertEqual(self.root.minsize(), (640, 480))
        self.assertEqual(str(self.app.start_btn["state"]), "normal")
        self.assertEqual(str(self.app.cancel_btn["state"]), "disabled")
        self.assertEqual(str(self.app.open_folder_btn["state"]), "disabled")
        self.assertEqual(str(self.app.video_entry["state"]), "normal")
        self.assertEqual(str(self.app.target_combo["state"]), "normal")
        self.assertEqual(str(self.app.model_combo["state"]), "readonly")
        self.assertEqual(str(self.app.original_chk["state"]), "normal")
        self.assertIn("Ready", self.app.status_var.get())
        self.assertEqual(self.app.progress_bar["value"], 0)

    def test_ui_control_locking_and_unlocking(self):
        """Verify all input controls lock when running and unlock when finished."""
        # 1. Simulate process start (locking)
        self.app._set_processing_state(True)
        self.assertEqual(str(self.app.start_btn["state"]), "disabled")
        self.assertEqual(str(self.app.cancel_btn["state"]), "normal")
        self.assertEqual(str(self.app.open_folder_btn["state"]), "disabled")
        self.assertEqual(str(self.app.video_entry["state"]), "disabled")
        self.assertEqual(str(self.app.browse_btn["state"]), "disabled")
        self.assertEqual(str(self.app.target_combo["state"]), "disabled")
        self.assertEqual(str(self.app.model_combo["state"]), "disabled")
        self.assertEqual(str(self.app.original_chk["state"]), "disabled")

        # 2. Simulate process finish (unlocking)
        self.app._set_processing_state(False)
        self.assertEqual(str(self.app.start_btn["state"]), "normal")
        self.assertEqual(str(self.app.cancel_btn["state"]), "disabled")
        self.assertEqual(str(self.app.video_entry["state"]), "normal")
        self.assertEqual(str(self.app.browse_btn["state"]), "normal")
        self.assertEqual(str(self.app.target_combo["state"]), "normal")
        self.assertEqual(str(self.app.model_combo["state"]), "readonly")
        self.assertEqual(str(self.app.original_chk["state"]), "normal")

    def test_ui_cancel_button_triggers_pipeline_cancellation(self):
        """Verify clicking cancel signals the pipeline and updates status."""
        self.app._set_processing_state(True)
        self.assertFalse(self.app.pipeline.is_cancelled())

        self.app._on_cancel()
        self.assertTrue(self.app.pipeline.is_cancelled())
        self.assertEqual(str(self.app.cancel_btn["state"]), "disabled")
        self.assertIn("Cancelling", self.app.status_var.get())

    def test_ui_progress_and_status_parsing(self):
        """Verify log messages dynamically update progress bar and status label."""
        # Milestone: Loading speech model
        self.app._handle_log_message("Loading speech model 'small'...")
        self.assertGreater(self.app.progress_bar["value"], 0)
        self.assertIn("speech model", self.app.status_var.get().lower())

        # Milestone: Detected language
        self.app._handle_log_message("Detected spoken language: en")
        self.assertEqual(self.app._detected_lang, "en")
        self.assertIn("en", self.app.status_var.get())

        # Progress: Transcription percentage
        self.app._handle_log_message("  transcription 50%")
        self.assertIn("50%", self.app.status_var.get())
        self.assertGreaterEqual(self.app.progress_bar["value"], 30)

        # Milestone: Saved original subtitles
        fake_orig = os.path.abspath("test_video.en.srt")
        self.app._handle_log_message(f"Saved original subtitles: {fake_orig}")
        self.assertEqual(self.app._saved_original_path, fake_orig)

        # Progress: Translation line count
        self.app._handle_log_message("  translation 50/100 lines")
        self.assertIn("50/100", self.app.status_var.get())
        self.assertGreater(self.app.progress_bar["value"], 70)

        # Milestone: Done translated subtitle
        fake_trans = os.path.abspath("test_video.ar.srt")
        self.app._handle_log_message(f"Done! Subtitle file: {fake_trans}")
        self.assertEqual(self.app._saved_translated_path, fake_trans)
        self.assertEqual(self.app.progress_bar["value"], 100)

    def test_ui_completion_feedback_mentions_both_files(self):
        """Verify completion dialog mentions both original and translated files."""
        self.app._saved_original_path = "C:/videos/test.en.srt"
        self.app._saved_translated_path = "C:/videos/test.ar.srt"
        self.app._detected_lang = "en"
        self.app._target_lang_code = "ar"

        with patch("tkinter.messagebox.showinfo") as mock_info:
            self.app._on_worker_completed("C:/videos/test.ar.srt")
            mock_info.assert_called_once()
            args = mock_info.call_args[0]
            self.assertEqual(args[0], "Done")
            msg_text = args[1]
            self.assertIn("test.en.srt", msg_text)
            self.assertIn("test.ar.srt", msg_text)
            self.assertIn("Completed successfully", self.app.status_var.get())
            self.assertEqual(self.app.progress_bar["value"], 100)

    def test_ui_cancellation_completion_flow(self):
        """Verify cancelled worker shows clear cancellation dialog."""
        self.app.pipeline.cancel()
        with patch("tkinter.messagebox.showinfo") as mock_info:
            self.app._on_worker_completed(None)
            mock_info.assert_called_once()
            args = mock_info.call_args[0]
            self.assertEqual(args[0], "Cancelled")
            self.assertEqual("Process cancelled.", self.app.status_var.get())
            self.assertEqual(self.app.progress_bar["value"], 0)

    def test_ui_no_speech_detected_flow(self):
        """Verify no-speech detected scenario displays warning dialog."""
        self.app._no_speech = True
        with patch("tkinter.messagebox.showwarning") as mock_warn:
            self.app._on_worker_completed(None)
            mock_warn.assert_called_once()
            self.assertEqual(mock_warn.call_args[0][0], "No Speech Detected")
            self.assertIn("No speech", self.app.status_var.get())

    def test_ui_target_matches_source_flow(self):
        """Verify matching source and target languages skips translation with clear feedback."""
        self.app._target_matched_source = True
        self.app._saved_original_path = "C:/videos/test.en.srt"
        with patch("tkinter.messagebox.showinfo") as mock_info:
            self.app._on_worker_completed(None)
            mock_info.assert_called_once()
            self.assertEqual(mock_info.call_args[0][0], "Done")
            self.assertIn("test.en.srt", mock_info.call_args[0][1])

    def test_ui_window_closing_idle(self):
        """Verify closing the window while idle destroys immediately without prompts."""
        with patch.object(self.root, "destroy") as mock_destroy:
            self.app._on_closing()
            mock_destroy.assert_called_once()

    def test_ui_window_closing_during_processing_prompts_user(self):
        """Verify closing while worker is running prompts confirmation before cancelling."""
        self.app._is_processing = True
        mock_thread = MagicMock()
        mock_thread.is_alive.return_value = True
        self.app._worker_thread = mock_thread

        with patch("tkinter.messagebox.askyesno", return_value=False) as mock_ask:
            with patch.object(self.root, "destroy") as mock_destroy:
                self.app._on_closing()
                mock_ask.assert_called_once()
                # User answered No: window is NOT destroyed, pipeline NOT cancelled
                mock_destroy.assert_not_called()
                self.assertFalse(self.app.pipeline.is_cancelled())

        with patch("tkinter.messagebox.askyesno", return_value=True) as mock_ask:
            with patch.object(self.root, "destroy") as mock_destroy:
                self.app._on_closing()
                mock_ask.assert_called_once()
                # User answered Yes: pipeline cancelled and window destroyed
                self.assertTrue(self.app.pipeline.is_cancelled())
                mock_destroy.assert_called_once()

    def test_ui_open_folder_action(self):
        """Verify open folder action triggers system file explorer."""
        self.app._last_output_dir = "C:/fake/output/dir"
        with patch("os.path.isdir", return_value=True):
            if os.name == "nt":
                with patch("os.startfile") as mock_startfile:
                    self.app._on_open_folder()
                    mock_startfile.assert_called_once_with("C:/fake/output/dir")
            else:
                with patch("subprocess.Popen") as mock_popen:
                    self.app._on_open_folder()
                    mock_popen.assert_called_once()

    def test_ui_start_validation(self):
        """Verify empty and non-existent video paths are caught before worker starts."""
        # Empty path
        self.app.video_var.set("")
        with patch("tkinter.messagebox.showwarning") as mock_warn:
            self.app._on_start()
            mock_warn.assert_called_once_with("No Video Selected", "Please select a video or audio file first.")
            self.assertFalse(self.app._is_processing)

        # Non-existent file
        self.app.video_var.set("C:/this/path/does/not/exist.mp4")
        with patch("tkinter.messagebox.showerror") as mock_err:
            self.app._on_start()
            mock_err.assert_called_once()
            self.assertIn("File Not Found", mock_err.call_args[0][0])
            self.assertFalse(self.app._is_processing)

    def test_extract_target_code(self):
        """Verify target language code parsing from combobox string."""
        self.app.target_var.set("Arabic (ar)")
        self.assertEqual(self.app._extract_target_code(), "ar")

        self.app.target_var.set("French (fr)")
        self.assertEqual(self.app._extract_target_code(), "fr")

        self.app.target_var.set("en")
        self.assertEqual(self.app._extract_target_code(), "en")

    def test_ui_open_editor_integration(self):
        """Verify Review & Edit button opens SubtitleEditorWindow with available tracks."""
        self.app._saved_translated_path = "C:/fake/test.ar.srt"
        self.app._saved_original_path = "C:/fake/test.en.srt"
        self.app._target_lang_code = "ar"
        self.app._detected_lang = "en"

        mock_segs = [{"start": 0.0, "end": 2.0, "text": "Hello"}]

        with patch("os.path.exists", return_value=True):
            with patch("app.services.subtitles.srt_service.read_srt", return_value=mock_segs):
                with patch("app.ui.components.subtitle_editor.SubtitleEditorWindow") as mock_editor_win:
                    self.app._on_open_editor()
                    mock_editor_win.assert_called_once()
                    kwargs = mock_editor_win.call_args[1]
                    tracks = kwargs.get("tracks", {})
                    self.assertIn("Translated (ar)", tracks)
                    self.assertIn("Original (en)", tracks)

    def test_ui_editor_save_callback_persists_to_disk(self):
        """Verify the editor receives a save callback that writes committed edits to disk."""
        import tempfile

        with tempfile.TemporaryDirectory() as tmp_dir:
            srt_path = os.path.join(tmp_dir, "captions.ar.srt")
            with open(srt_path, "w", encoding="utf-8") as handle:
                handle.write("1\n00:00:00,000 --> 00:00:02,000\nمرحبا\n")

            self.app._saved_translated_path = srt_path
            self.app._saved_original_path = None
            self.app._target_lang_code = "ar"

            captured = {}

            class FakeEditorWindow:
                def __init__(self, parent=None, tracks=None, on_save_callback=None, **kwargs):
                    captured["tracks"] = tracks
                    captured["on_save_callback"] = on_save_callback

                def focus_set(self):
                    pass

            with patch(
                "app.ui.components.subtitle_editor.SubtitleEditorWindow",
                FakeEditorWindow,
            ):
                self.app._on_open_editor()

            save_callback = captured.get("on_save_callback")
            self.assertIsNotNone(save_callback, "editor was opened without an on_save_callback")

            track_name = next(iter(captured["tracks"]))
            save_callback(track_name, [{"start": 0.0, "end": 2.0, "text": "نص معدّل"}])

            with open(srt_path, "r", encoding="utf-8") as handle:
                saved = handle.read()

        self.assertIn("نص معدّل", saved)
        self.assertNotIn("مرحبا", saved)


class TestUIEntryPoints(unittest.TestCase):
    def test_launch_gui_signature_and_instantiation(self):
        """Verify launch_gui function exists and instantiates MainWindow cleanly."""
        with patch("app.ui.main_window.MainWindow.run") as mock_run:
            launch_gui()
            mock_run.assert_called_once()


if __name__ == "__main__":
    unittest.main()
