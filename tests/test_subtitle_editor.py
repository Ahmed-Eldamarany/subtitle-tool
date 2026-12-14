"""
Comprehensive unit tests for SubtitleEditor component and SubtitleEditorWindow.
Tests table population, text editing, timestamp editing, validation, Arabic RTL support,
working-copy isolation, save/discard behavior, export integration, and empty lists.
"""
import copy
import os
import tempfile
import tkinter as tk
import unittest
from unittest.mock import MagicMock, patch

from app.services.subtitles.srt_service import parse_ts, read_srt, write_srt
from app.ui.components.subtitle_editor import (
    SubtitleEditor,
    SubtitleEditorWindow,
    is_arabic_text,
)


class TestSubtitleEditor(unittest.TestCase):
    def setUp(self):
        self.root = tk.Tk()
        self.root.withdraw()
        self.editor = SubtitleEditor(self.root)

        self.sample_segments = [
            {"start": 1.0, "end": 4.5, "text": "Hello and welcome to DevOps."},
            {"start": 5.0, "end": 9.25, "text": "In this course you will learn Docker and Kubernetes."},
            {"start": 10.0, "end": 14.0, "text": "مرحباً بكم في دورة الحوسبة السحابية."},
        ]

    def tearDown(self):
        try:
            self.root.destroy()
        except Exception:
            pass

    def test_display_subtitle_segments_in_table(self):
        """Verify segments are loaded into Treeview with correct columns and formatted timestamps."""
        self.editor.load_track("English", self.sample_segments)

        children = self.editor.tree.get_children()
        self.assertEqual(len(children), 3)

        # Inspect first row values: (idx, start, end, duration, text)
        row0 = self.editor.tree.item(children[0])["values"]
        self.assertEqual(row0[0], 1)
        self.assertEqual(row0[1], "00:00:01,000")
        self.assertEqual(row0[2], "00:00:04,500")
        self.assertEqual(row0[3], "3.50s")
        self.assertEqual(row0[4], "Hello and welcome to DevOps.")

        # Inspect Arabic row
        row2 = self.editor.tree.item(children[2])["values"]
        self.assertEqual(row2[0], 3)
        self.assertEqual(row2[1], "00:00:10,000")
        self.assertEqual(row2[2], "00:00:14,000")
        self.assertIn("مرحباً", row2[4])

    def test_selecting_segment_populates_editor_form(self):
        """Verify selecting a row populates start, end, duration, and text in the detail panel."""
        self.editor.load_track("Track1", self.sample_segments)

        # Select second row
        self.editor.tree.selection_set("1")
        self.editor._on_row_selected()

        self.assertEqual(self.editor._selected_index, 1)
        self.assertEqual(self.editor.start_var.get(), "00:00:05,000")
        self.assertEqual(self.editor.end_var.get(), "00:00:09,250")
        self.assertEqual(self.editor.duration_var.get(), "4.25s")
        self.assertEqual(
            self.editor.text_editor.get("1.0", "end-1c"),
            "In this course you will learn Docker and Kubernetes.",
        )
        self.assertFalse(self.editor.rtl_var.get())

    def test_edit_subtitle_text(self):
        """Verify editing subtitle text updates the working copy and marks track as dirty."""
        self.editor.load_track("Track1", self.sample_segments)
        self.assertFalse(self.editor.has_unsaved_changes())

        # Edit text of segment 0
        self.editor.apply_segment_edit(0, "00:00:01,000", "00:00:04,500", "Corrected subtitle text.")

        working = self.editor.get_working_segments()
        self.assertEqual(working[0]["text"], "Corrected subtitle text.")
        self.assertTrue(self.editor.has_unsaved_changes())
        self.assertIn("Unsaved changes", self.editor.dirty_status_var.get())

        # Verify Treeview was refreshed
        row0 = self.editor.tree.item("0")["values"]
        self.assertEqual(row0[4], "Corrected subtitle text.")

    def test_edit_timestamps_valid(self):
        """Verify updating timestamps with valid formats changes start and end values accurately."""
        self.editor.load_track("Track1", self.sample_segments)

        self.editor.apply_segment_edit(0, "00:00:02,150", "00:00:06,800", "Hello")

        working = self.editor.get_working_segments()
        self.assertEqual(working[0]["start"], 2.15)
        self.assertEqual(working[0]["end"], 6.8)

        # Check Treeview formatted strings
        row0 = self.editor.tree.item("0")["values"]
        self.assertEqual(row0[1], "00:00:02,150")
        self.assertEqual(row0[2], "00:00:06,800")
        self.assertEqual(row0[3], "4.65s")

    def test_invalid_timestamp_rejection(self):
        """Verify invalid timestamp strings raise ValueError and do not mutate segment."""
        self.editor.load_track("Track1", self.sample_segments)

        # Malformed start time
        with self.assertRaises(ValueError) as cm:
            self.editor.apply_segment_edit(0, "invalid-time", "00:00:04,500", "Text")
        self.assertIn("Invalid Start Time", str(cm.exception))

        # Malformed end time
        with self.assertRaises(ValueError) as cm:
            self.editor.apply_segment_edit(0, "00:00:01,000", "99:99:99,999", "Text")
        self.assertIn("Invalid End Time", str(cm.exception))

        # Inverted interval (end <= start)
        with self.assertRaises(ValueError) as cm:
            self.editor.apply_segment_edit(0, "00:00:05,000", "00:00:02,000", "Text")
        self.assertIn("must be greater than start time", str(cm.exception))

        # Equal interval (duration = 0)
        with self.assertRaises(ValueError) as cm:
            self.editor.apply_segment_edit(0, "00:00:03,000", "00:00:03,000", "Text")
        self.assertIn("Zero or negative intervals are not allowed", str(cm.exception))

        # Verify original working data was untouched after rejected edits
        working = self.editor.get_working_segments()
        self.assertEqual(working[0]["start"], 1.0)
        self.assertEqual(working[0]["end"], 4.5)

    def test_arabic_rtl_text_handling(self):
        """Verify Arabic characters trigger RTL detection and right-alignment tag."""
        # 1. Helper function test
        self.assertTrue(is_arabic_text("مرحباً بكم"))
        self.assertTrue(is_arabic_text("DevOps و الحوسبة"))
        self.assertFalse(is_arabic_text("Hello World 123!"))

        # 2. Selecting Arabic row in editor
        self.editor.load_track("Track1", self.sample_segments)
        self.editor.tree.selection_set("2")
        self.editor._on_row_selected()

        # RTL checkbox should be checked automatically
        self.assertTrue(self.editor.rtl_var.get())

        # Check tag formatting
        ranges = self.editor.text_editor.tag_ranges("rtl")
        self.assertTrue(len(ranges) > 0)

    def test_save_and_discard_behavior(self):
        """Verify save_changes commits edits and discard_changes reverts them safely."""
        self.editor.load_track("Track1", self.sample_segments)

        # 1. Make an edit
        self.editor.apply_segment_edit(0, "00:00:02,000", "00:00:05,000", "Edited Version")
        self.assertTrue(self.editor.has_unsaved_changes())

        # 2. Discard changes
        self.editor.discard_changes()
        self.assertFalse(self.editor.has_unsaved_changes())
        reverted = self.editor.get_working_segments()
        self.assertEqual(reverted[0]["text"], "Hello and welcome to DevOps.")
        self.assertEqual(reverted[0]["start"], 1.0)

        # 3. Make another edit and save
        self.editor.apply_segment_edit(0, "00:00:02,000", "00:00:05,000", "Committed Edit")
        saved = self.editor.save_changes()
        self.assertFalse(self.editor.has_unsaved_changes())
        self.assertEqual(saved[0]["text"], "Committed Edit")

        # Discard after save should keep committed edit
        self.editor.discard_changes()
        self.assertEqual(self.editor.get_working_segments()[0]["text"], "Committed Edit")

    def test_preserving_original_data_isolation(self):
        """Verify editing in the editor never mutates the input list passed to load_track."""
        external_list = copy.deepcopy(self.sample_segments)
        self.editor.load_track("Track1", external_list)

        # Edit in editor
        self.editor.apply_segment_edit(0, "00:00:03,000", "00:00:07,000", "Completely different text")

        # Check that external_list was completely unaffected
        self.assertEqual(external_list[0]["text"], "Hello and welcome to DevOps.")
        self.assertEqual(external_list[0]["start"], 1.0)
        self.assertEqual(external_list[0]["end"], 4.5)

    def test_export_edited_subtitles_to_srt(self):
        """Verify exported SRT file reflects user's latest working edits with correct formatting."""
        self.editor.load_track("Track1", self.sample_segments)

        # Apply edit to segment 1
        self.editor.apply_segment_edit(1, "00:00:06,000", "00:00:10,500", "Updated Docker Line")

        with tempfile.NamedTemporaryFile(suffix=".srt", delete=False) as tmp:
            tmp_path = tmp.name

        try:
            exported_path = self.editor.export_srt(tmp_path)
            self.assertEqual(exported_path, tmp_path)

            # Read back using read_srt
            re_read = read_srt(tmp_path)
            self.assertEqual(len(re_read), 3)
            self.assertEqual(re_read[1]["start"], 6.0)
            self.assertEqual(re_read[1]["end"], 10.5)
            self.assertEqual(re_read[1]["text"], "Updated Docker Line")
            # Verify Arabic segment was exported with exact UTF-8 characters
            self.assertEqual(re_read[2]["text"], "مرحباً بكم في دورة الحوسبة السحابية.")
        finally:
            if os.path.exists(tmp_path):
                os.remove(tmp_path)

    def test_empty_subtitle_list_handling(self):
        """Verify loading an empty list displays cleanly without raising exceptions."""
        self.editor.load_track("EmptyTrack", [])
        self.assertEqual(len(self.editor.tree.get_children()), 0)
        self.assertFalse(self.editor.has_unsaved_changes())
        self.assertEqual(len(self.editor.get_working_segments()), 0)

        # Verify editing form remains safely disabled
        self.assertEqual(str(self.editor.start_entry["state"]), "disabled")
        self.assertEqual(str(self.editor.apply_btn["state"]), "disabled")


class TestSubtitleEditorWindow(unittest.TestCase):
    def setUp(self):
        self.root = tk.Tk()
        self.root.withdraw()

    def tearDown(self):
        try:
            self.root.destroy()
        except Exception:
            pass

    def test_editor_window_multi_track_instantiation(self):
        """Verify SubtitleEditorWindow loads multiple tracks (e.g. Original and Translated)."""
        tracks = {
            "Original (en)": {
                "segments": [{"start": 0.0, "end": 2.0, "text": "Hello"}],
                "file_path": "C:/fake/path.en.srt",
            },
            "Translated (ar)": {
                "segments": [{"start": 0.0, "end": 2.0, "text": "مرحبا"}],
                "file_path": "C:/fake/path.ar.srt",
            },
        }

        win = SubtitleEditorWindow(parent=self.root, tracks=tracks)
        self.assertEqual(len(win.editor._tracks), 2)
        self.assertIn("Original (en)", win.editor._tracks)
        self.assertIn("Translated (ar)", win.editor._tracks)

        # Switch to Arabic track and check text
        win.editor._switch_track("Translated (ar)")
        children = win.editor.tree.get_children()
        self.assertEqual(len(children), 1)
        self.assertEqual(win.editor.tree.item(children[0])["values"][4], "مرحبا")

        win.destroy()


if __name__ == "__main__":
    unittest.main()
