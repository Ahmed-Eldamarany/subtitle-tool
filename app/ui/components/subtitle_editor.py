"""
Integrated Subtitle Review and Editing component.
Provides structured tabular display, timestamp validation, in-place segment editing,
Arabic RTL support, working-copy safety (save/discard), and SRT export.
"""
import copy
import os
import re
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
from typing import Any, Callable, Dict, List, Optional

from app.core.logger import get_logger
from app.services.subtitles.srt_service import fmt_ts, parse_ts, unique_path, write_srt

logger = get_logger("ui.editor")


def is_arabic_text(text: str) -> bool:
    """Checks if text contains Arabic Unicode characters."""
    return bool(re.search(r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]", text))


class SubtitleEditor(ttk.Frame):
    """
    Reusable frame widget for viewing, editing, and validating subtitle segments.
    Maintains a safe working copy and isolates edits from source data.
    """

    def __init__(
        self,
        parent: tk.Widget,
        on_save_callback: Optional[Callable[[str, List[Dict[str, Any]]], None]] = None,
        on_export_callback: Optional[Callable[[str, str], None]] = None,
        **kwargs,
    ):
        super().__init__(parent, **kwargs)
        self.on_save_callback = on_save_callback
        self.on_export_callback = on_export_callback

        # Tracks storage: {track_name: {"original": list, "working": list, "file_path": str, "dirty": bool}}
        self._tracks: Dict[str, Dict[str, Any]] = {}
        self._current_track_name: Optional[str] = None
        self._selected_index: Optional[int] = None

        self._setup_variables()
        self._build_ui()

    def _setup_variables(self) -> None:
        self.track_var = tk.StringVar()
        self.start_var = tk.StringVar()
        self.end_var = tk.StringVar()
        self.duration_var = tk.StringVar(value="0.00s")
        self.segment_info_var = tk.StringVar(value="Select a subtitle segment from the table above to edit.")
        self.dirty_status_var = tk.StringVar(value="")
        self.filter_var = tk.StringVar()

    def _build_ui(self) -> None:
        # Modern treeview styling
        style = ttk.Style(self)
        style.configure("Treeview", rowheight=26, font=("Segoe UI", 9))
        style.configure("Treeview.Heading", font=("Segoe UI", 9, "bold"))

        # 1. Top Control Bar (Track selection & actions)
        top_bar = ttk.Frame(self, padding="0 0 0 8")
        top_bar.pack(fill="x")

        ttk.Label(top_bar, text="Subtitle Track:").pack(side="left", padx=(0, 6))
        self.track_combo = ttk.Combobox(
            top_bar,
            textvariable=self.track_var,
            state="readonly",
            width=24,
        )
        self.track_combo.pack(side="left", padx=(0, 8))
        self.track_combo.bind("<<ComboboxSelected>>", self._on_track_changed)

        self.open_srt_btn = ttk.Button(top_bar, text="Open SRT...", command=self._on_open_srt_file)
        self.open_srt_btn.pack(side="left", padx=(0, 14))

        self.dirty_label = ttk.Label(
            top_bar,
            textvariable=self.dirty_status_var,
            font=("Segoe UI", 9, "italic"),
            foreground="#b22222",
        )
        self.dirty_label.pack(side="left", padx=(0, 10))

        # Top Action Buttons
        self.export_btn = ttk.Button(top_bar, text="Export to SRT...", command=self._on_export)
        self.export_btn.pack(side="right", padx=(6, 0))

        self.discard_btn = ttk.Button(top_bar, text="Discard Changes", command=self._on_discard)
        self.discard_btn.pack(side="right", padx=(6, 0))

        self.save_btn = ttk.Button(top_bar, text="Save Changes", command=self._on_save, style="Accent.TButton")
        self.save_btn.pack(side="right")

        # Live Search / Filter Row
        search_frame = ttk.Frame(self, padding="0 0 0 6")
        search_frame.pack(fill="x")

        ttk.Label(search_frame, text="Filter Text / #:", font=("Segoe UI", 9)).pack(side="left", padx=(0, 6))
        self.search_entry = ttk.Entry(search_frame, textvariable=self.filter_var, width=28)
        self.search_entry.pack(side="left", padx=(0, 6))
        self.filter_var.trace_add("write", lambda *args: self._populate_table())

        self.clear_filter_btn = ttk.Button(
            search_frame,
            text="Clear",
            command=lambda: self.filter_var.set(""),
            width=6,
        )
        self.clear_filter_btn.pack(side="left")

        self.count_label = ttk.Label(search_frame, text="", font=("Segoe UI", 8, "italic"), foreground="#555")
        self.count_label.pack(side="right")

        # 2. Main Subtitle Table (Treeview)
        table_frame = ttk.Frame(self)
        table_frame.pack(fill="both", expand=True, pady=(0, 10))

        columns = ("idx", "start", "end", "duration", "text")
        self.tree = ttk.Treeview(table_frame, columns=columns, show="headings", selectmode="browse")

        self.tree.heading("idx", text="#")
        self.tree.heading("start", text="Start Time")
        self.tree.heading("end", text="End Time")
        self.tree.heading("duration", text="Duration")
        self.tree.heading("text", text="Subtitle Text")

        self.tree.column("idx", width=50, minwidth=40, anchor="center")
        self.tree.column("start", width=105, minwidth=90, anchor="center")
        self.tree.column("end", width=105, minwidth=90, anchor="center")
        self.tree.column("duration", width=75, minwidth=60, anchor="center")
        self.tree.column("text", width=420, minwidth=200, anchor="w")

        v_scroll = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        h_scroll = ttk.Scrollbar(table_frame, orient="horizontal", command=self.tree.xview)
        self.tree.configure(yscrollcommand=v_scroll.set, xscrollcommand=h_scroll.set)

        self.tree.grid(row=0, column=0, sticky="nsew")
        v_scroll.grid(row=0, column=1, sticky="ns")
        h_scroll.grid(row=1, column=0, sticky="ew")

        table_frame.rowconfigure(0, weight=1)
        table_frame.columnconfigure(0, weight=1)

        self.tree.bind("<<TreeviewSelect>>", self._on_row_selected)

        # 3. Segment Detail & Editor Panel
        editor_frame = ttk.LabelFrame(self, text=" Edit Selected Segment ", padding="10 8 10 10")
        editor_frame.pack(fill="x")

        # Segment info label
        info_row = ttk.Frame(editor_frame)
        info_row.pack(fill="x", pady=(0, 6))
        ttk.Label(
            info_row,
            textvariable=self.segment_info_var,
            font=("Segoe UI", 9, "bold"),
        ).pack(side="left")

        # Timing inputs row
        timing_row = ttk.Frame(editor_frame)
        timing_row.pack(fill="x", pady=(0, 8))

        ttk.Label(timing_row, text="Start:").pack(side="left", padx=(0, 4))
        self.start_entry = ttk.Entry(timing_row, textvariable=self.start_var, width=14)
        self.start_entry.pack(side="left", padx=(0, 12))
        self.start_entry.bind("<FocusOut>", self._update_duration_display)

        ttk.Label(timing_row, text="End:").pack(side="left", padx=(0, 4))
        self.end_entry = ttk.Entry(timing_row, textvariable=self.end_var, width=14)
        self.end_entry.pack(side="left", padx=(0, 12))
        self.end_entry.bind("<FocusOut>", self._update_duration_display)

        ttk.Label(timing_row, text="Duration:").pack(side="left", padx=(0, 4))
        ttk.Label(
            timing_row,
            textvariable=self.duration_var,
            font=("Segoe UI", 9, "bold"),
            foreground="#2b5b84",
        ).pack(side="left", padx=(0, 16))

        self.apply_btn = ttk.Button(timing_row, text="Apply Changes to Row", command=self._on_apply_segment, style="Accent.TButton")
        self.apply_btn.pack(side="right")

        # Text input row with Arabic RTL handling
        text_label_row = ttk.Frame(editor_frame)
        text_label_row.pack(fill="x", pady=(0, 2))
        ttk.Label(text_label_row, text="Subtitle Text:").pack(side="left")

        self.rtl_var = tk.BooleanVar(value=False)
        self.rtl_check = ttk.Checkbutton(
            text_label_row,
            text="Right-to-Left (Arabic / RTL)",
            variable=self.rtl_var,
            command=self._on_toggle_rtl,
        )
        self.rtl_check.pack(side="right")

        self.text_editor = tk.Text(
            editor_frame,
            height=4,
            wrap="word",
            font=("Segoe UI", 10),
            relief="solid",
            borderwidth=1,
        )
        self.text_editor.pack(fill="x", pady=(0, 4))
        self.text_editor.tag_configure("rtl", justify="right")
        self.text_editor.tag_configure("ltr", justify="left")
        self.text_editor.bind("<KeyRelease>", self._on_text_modified)

        # Set initial disabled state for editor controls until row selected
        self._set_editor_inputs_state("disabled")

    def _set_editor_inputs_state(self, state: str) -> None:
        """Enables or disables segment editing widgets."""
        self.start_entry.configure(state=state)
        self.end_entry.configure(state=state)
        self.apply_btn.configure(state=state)
        self.rtl_check.configure(state=state)
        self.text_editor.configure(state="normal" if state == "normal" else "disabled")

    # -------------------------------------------------------------------------
    # Public Track & Data Management API
    # -------------------------------------------------------------------------

    def load_track(
        self,
        name: str,
        segments: List[Dict[str, Any]],
        file_path: Optional[str] = None,
        set_active: bool = True,
    ) -> None:
        """
        Loads a subtitle track, creating an isolated working copy to preserve original data.
        """
        # Create deep copies to ensure caller's data is never modified unintentionally
        original_copy = copy.deepcopy(segments or [])
        working_copy = copy.deepcopy(segments or [])

        self._tracks[name] = {
            "original": original_copy,
            "working": working_copy,
            "file_path": file_path,
            "dirty": False,
        }

        # Update track combobox options
        track_names = list(self._tracks.keys())
        self.track_combo.configure(values=track_names)

        if set_active or self._current_track_name is None:
            self.track_var.set(name)
            self._switch_track(name)

    def get_working_segments(self, track_name: Optional[str] = None) -> List[Dict[str, Any]]:
        """Returns the current working segments (with user edits) for the track."""
        name = track_name or self._current_track_name
        if not name or name not in self._tracks:
            return []
        return copy.deepcopy(self._tracks[name]["working"])

    def get_original_segments(self, track_name: Optional[str] = None) -> List[Dict[str, Any]]:
        """Returns the untouched original segments for the track."""
        name = track_name or self._current_track_name
        if not name or name not in self._tracks:
            return []
        return copy.deepcopy(self._tracks[name]["original"])

    def has_unsaved_changes(self, track_name: Optional[str] = None) -> bool:
        """Checks if a track has uncommitted modifications."""
        name = track_name or self._current_track_name
        if not name or name not in self._tracks:
            return False
        return self._tracks[name]["dirty"]

    # -------------------------------------------------------------------------
    # Track Switching & Table Rendering
    # -------------------------------------------------------------------------

    def _switch_track(self, name: str) -> None:
        if name not in self._tracks:
            return

        self._current_track_name = name
        self._selected_index = None
        self._clear_editor_form()

        # Update dirty indicator
        self._update_dirty_indicator()

        # Populate treeview
        self._populate_table()

    def _on_track_changed(self, event=None) -> None:
        new_track = self.track_var.get()
        if new_track and new_track != self._current_track_name:
            self._switch_track(new_track)

    def _on_open_srt_file(self) -> None:
        """Allows opening any external SRT file into a new track within the editor."""
        from app.services.subtitles.srt_service import read_srt
        path = filedialog.askopenfilename(
            title="Open Subtitle File (.srt)",
            filetypes=[("SRT Subtitles", "*.srt"), ("All Files", "*.*")],
            parent=self.winfo_toplevel(),
        )
        if path and os.path.exists(path):
            try:
                base_name = os.path.basename(path)
                track_name = base_name
                counter = 1
                while track_name in self._tracks:
                    track_name = f"{base_name} ({counter})"
                    counter += 1

                segs = read_srt(path)
                self.load_track(track_name, segs, file_path=path, set_active=True)
            except Exception as e:
                messagebox.showerror(
                    "Error Reading SRT",
                    f"Could not load subtitle file:\n{e}",
                    parent=self.winfo_toplevel(),
                )

    def _populate_table(self) -> None:
        """Fills the treeview with segments from the active working copy (supports live filtering)."""
        # Clear existing rows
        for item in self.tree.get_children():
            self.tree.delete(item)

        if not self._current_track_name or self._current_track_name not in self._tracks:
            if hasattr(self, "count_label"):
                self.count_label.configure(text="")
            return

        segments = self._tracks[self._current_track_name]["working"]
        filter_query = self.filter_var.get().strip().lower() if hasattr(self, "filter_var") else ""
        visible_count = 0

        for i, seg in enumerate(segments, 1):
            text_preview = seg["text"].replace("\n", " ").strip()
            if filter_query:
                # Filter by text content or segment number
                if filter_query not in text_preview.lower() and filter_query != str(i):
                    continue

            start_str = fmt_ts(seg["start"])
            end_str = fmt_ts(seg["end"])
            duration = f"{max(seg['end'] - seg['start'], 0.0):.2f}s"
            self.tree.insert("", "end", iid=str(i - 1), values=(i, start_str, end_str, duration, text_preview))
            visible_count += 1

        if hasattr(self, "count_label"):
            if filter_query:
                self.count_label.configure(text=f"Showing {visible_count} of {len(segments)}")
            else:
                self.count_label.configure(text=f"Total: {len(segments)} segments")

        # Re-select row if index is still valid and in visible tree
        if self._selected_index is not None and str(self._selected_index) in self.tree.get_children():
            self.tree.selection_set(str(self._selected_index))
            self.tree.see(str(self._selected_index))

    # -------------------------------------------------------------------------
    # Row Selection & Editor Form
    # -------------------------------------------------------------------------

    def _on_row_selected(self, event=None) -> None:
        selected_items = self.tree.selection()
        if not selected_items or not self._current_track_name:
            self._clear_editor_form()
            return

        idx = int(selected_items[0])
        segments = self._tracks[self._current_track_name]["working"]
        if not (0 <= idx < len(segments)):
            self._clear_editor_form()
            return

        self._selected_index = idx
        seg = segments[idx]

        self._set_editor_inputs_state("normal")
        self.segment_info_var.set(f"Editing Segment #{idx + 1} of {len(segments)}")
        self.start_var.set(fmt_ts(seg["start"]))
        self.end_var.set(fmt_ts(seg["end"]))
        self._update_duration_display()

        # Populate text editor
        self.text_editor.configure(state="normal")
        self.text_editor.delete("1.0", "end")
        self.text_editor.insert("1.0", seg["text"])

        # Auto-detect Arabic / RTL text
        is_arabic = is_arabic_text(seg["text"])
        self.rtl_var.set(is_arabic)
        self._apply_text_alignment(is_arabic)

    def _clear_editor_form(self) -> None:
        self._selected_index = None
        self.segment_info_var.set("Select a subtitle segment from the table above to edit.")
        self.start_var.set("")
        self.end_var.set("")
        self.duration_var.set("0.00s")
        self.text_editor.configure(state="normal")
        self.text_editor.delete("1.0", "end")
        self._set_editor_inputs_state("disabled")

    def _update_duration_display(self, event=None) -> None:
        try:
            start_val = parse_ts(self.start_var.get())
            end_val = parse_ts(self.end_var.get())
            dur = end_val - start_val
            if dur >= 0:
                self.duration_var.set(f"{dur:.2f}s")
            else:
                self.duration_var.set("Invalid (End < Start)")
        except Exception:
            self.duration_var.set("--")

    def _on_toggle_rtl(self) -> None:
        self._apply_text_alignment(self.rtl_var.get())

    def _apply_text_alignment(self, is_rtl: bool) -> None:
        tag_to_add = "rtl" if is_rtl else "ltr"
        tag_to_remove = "ltr" if is_rtl else "rtl"
        self.text_editor.tag_remove(tag_to_remove, "1.0", "end")
        self.text_editor.tag_add(tag_to_add, "1.0", "end")

    def _on_text_modified(self, event=None) -> None:
        # Auto-switch RTL checkbox if Arabic text is typed
        current_text = self.text_editor.get("1.0", "end-1c")
        if is_arabic_text(current_text) and not self.rtl_var.get():
            self.rtl_var.set(True)
            self._apply_text_alignment(True)

    # -------------------------------------------------------------------------
    # Editing, Validation, and In-Place Updates
    # -------------------------------------------------------------------------

    def apply_segment_edit(
        self,
        index: int,
        start_str: str,
        end_str: str,
        text: str,
    ) -> None:
        """
        Validates timestamp inputs and interval safety, then updates the working copy at index.

        Raises:
            IndexError: If index is out of bounds.
            ValueError: If timestamp format is invalid or interval is invalid (end <= start).
        """
        if not self._current_track_name or self._current_track_name not in self._tracks:
            raise RuntimeError("No active subtitle track loaded.")

        segments = self._tracks[self._current_track_name]["working"]
        if not (0 <= index < len(segments)):
            raise IndexError(f"Segment index {index} out of range (total: {len(segments)}).")

        # 1. Parse and validate timestamps
        try:
            start_sec = parse_ts(start_str)
        except ValueError as e:
            raise ValueError(f"Invalid Start Time: {e}") from e

        try:
            end_sec = parse_ts(end_str)
        except ValueError as e:
            raise ValueError(f"Invalid End Time: {e}") from e

        if start_sec < 0:
            raise ValueError("Start time cannot be negative.")

        if end_sec <= start_sec:
            raise ValueError(
                f"End time ({end_str}) must be greater than start time ({start_str}). "
                "Zero or negative intervals are not allowed."
            )

        # 2. Update working segment
        segments[index]["start"] = start_sec
        segments[index]["end"] = end_sec
        segments[index]["text"] = text.strip()

        # 3. Mark track as dirty
        self._tracks[self._current_track_name]["dirty"] = True
        self._update_dirty_indicator()

        # 4. Refresh treeview row
        item_id = str(index)
        duration = f"{end_sec - start_sec:.2f}s"
        preview = text.replace("\n", " ").strip()
        self.tree.item(item_id, values=(index + 1, fmt_ts(start_sec), fmt_ts(end_sec), duration, preview))

    def _on_apply_segment(self) -> None:
        """UI button callback to apply changes from the detail panel."""
        if self._selected_index is None:
            return

        start_str = self.start_var.get().strip()
        end_str = self.end_var.get().strip()
        text = self.text_editor.get("1.0", "end-1c").strip()

        try:
            self.apply_segment_edit(self._selected_index, start_str, end_str, text)
        except ValueError as e:
            messagebox.showerror("Validation Error", str(e), parent=self)
            return

    # -------------------------------------------------------------------------
    # Save, Discard, and Export Operations
    # -------------------------------------------------------------------------

    def save_changes(self, track_name: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        Commits working edits into original storage, clears dirty flag, and returns updated segments.
        """
        name = track_name or self._current_track_name
        if not name or name not in self._tracks:
            return []

        track = self._tracks[name]
        track["original"] = copy.deepcopy(track["working"])
        track["dirty"] = False
        self._update_dirty_indicator()

        logger.info("Committed subtitle edits for track '%s' (%d segments)", name, len(track["original"]))

        if self.on_save_callback:
            try:
                self.on_save_callback(name, copy.deepcopy(track["original"]))
            except Exception as e:
                logger.warning("on_save_callback raised exception: %s", e)

        return copy.deepcopy(track["original"])

    def discard_changes(self, track_name: Optional[str] = None) -> None:
        """
        Reverts working edits back to original storage, discarding uncommitted modifications.
        """
        name = track_name or self._current_track_name
        if not name or name not in self._tracks:
            return

        track = self._tracks[name]
        track["working"] = copy.deepcopy(track["original"])
        track["dirty"] = False
        self._update_dirty_indicator()

        logger.info("Discarded uncommitted edits for track '%s'", name)
        self._populate_table()

        if self._selected_index is not None:
            self._on_row_selected()

    def export_srt(self, target_path: str, track_name: Optional[str] = None) -> str:
        """
        Exports the current working segments of the track to an SRT file.
        Uses safe unique path if target already exists and cannot be overwritten.
        """
        name = track_name or self._current_track_name
        if not name or name not in self._tracks:
            raise RuntimeError("No active track to export.")

        segments = self._tracks[name]["working"]
        write_srt(segments, target_path)
        logger.info("Exported track '%s' (%d segments) to %s", name, len(segments), target_path)

        if self.on_export_callback:
            try:
                self.on_export_callback(name, target_path)
            except Exception as e:
                logger.warning("on_export_callback raised exception: %s", e)

        return target_path

    def _on_save(self) -> None:
        if not self._current_track_name:
            return

        # If a row is currently being edited, apply it first
        if self._selected_index is not None:
            self._on_apply_segment()

        self.save_changes()
        messagebox.showinfo("Saved", f"Changes for track '{self._current_track_name}' have been saved.", parent=self)

    def _on_discard(self) -> None:
        if not self._current_track_name:
            return

        if not self.has_unsaved_changes():
            messagebox.showinfo("No Changes", "No unsaved modifications to discard.", parent=self)
            return

        if messagebox.askyesno(
            "Discard Changes",
            f"Are you sure you want to discard all uncommitted edits for '{self._current_track_name}'?",
            parent=self,
        ):
            self.discard_changes()

    def _on_export(self) -> None:
        if not self._current_track_name:
            return

        track = self._tracks[self._current_track_name]
        default_path = track.get("file_path") or "subtitles.srt"
        initialdir = os.path.dirname(default_path) if os.path.exists(os.path.dirname(default_path)) else None
        initialfile = os.path.basename(default_path)

        path = filedialog.asksaveasfilename(
            title=f"Export '{self._current_track_name}' to SRT",
            initialdir=initialdir,
            initialfile=initialfile,
            defaultextension=".srt",
            filetypes=[("SRT Subtitles", "*.srt"), ("All Files", "*.*")],
            parent=self,
        )
        if not path:
            return

        try:
            self.export_srt(path)
            messagebox.showinfo("Export Successful", f"Subtitles exported successfully to:\n{path}", parent=self)
        except Exception as e:
            logger.exception("Export failed: %s", e)
            messagebox.showerror("Export Failed", f"Could not export subtitle file:\n{e}", parent=self)

    def _update_dirty_indicator(self) -> None:
        if self._current_track_name and self._tracks[self._current_track_name]["dirty"]:
            self.dirty_status_var.set("● Unsaved changes")
        else:
            self.dirty_status_var.set("")


class SubtitleEditorWindow(tk.Toplevel):
    """
    Dedicated modal / top-level window hosting the SubtitleEditor component.
    """

    def __init__(
        self,
        parent: tk.Tk,
        tracks: Optional[Dict[str, Dict[str, Any]]] = None,
        on_save_callback: Optional[Callable[[str, List[Dict[str, Any]]], None]] = None,
        on_export_callback: Optional[Callable[[str, str], None]] = None,
        **kwargs,
    ):
        super().__init__(parent, **kwargs)
        self.title("Subtitle Editor & Review — Subtitle Maker")
        self.geometry("820x620")
        self.minsize(720, 520)

        self.editor = SubtitleEditor(
            self,
            on_save_callback=on_save_callback,
            on_export_callback=on_export_callback,
            padding="12 10 12 10",
        )
        self.editor.pack(fill="both", expand=True)

        if tracks:
            for name, track_info in tracks.items():
                self.editor.load_track(
                    name=name,
                    segments=track_info.get("segments", []),
                    file_path=track_info.get("file_path"),
                )

        self.protocol("WM_DELETE_WINDOW", self._on_close)

    def _on_close(self) -> None:
        if self.editor.has_unsaved_changes():
            if not messagebox.askyesno(
                "Unsaved Changes",
                "You have unsaved changes in the editor.\n\nDo you want to discard them and close the window?",
                parent=self,
            ):
                return
        self.destroy()
