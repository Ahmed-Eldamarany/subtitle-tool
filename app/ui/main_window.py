"""
Main desktop window for Subtitle Maker.
Provides a modern, native Windows ttk interface with progress reporting,
control locking, cancellation, high-DPI scaling, and output management.
"""
import os
import re
import sys
import threading
import tkinter as tk
from tkinter import filedialog, messagebox, scrolledtext, ttk
from typing import Any, Dict, List, Optional

from app.core.config import (
    APP_NAME,
    COMMON_TARGETS,
    DEFAULT_MODEL_SIZE,
    DEFAULT_SAVE_ORIGINAL,
    DEFAULT_TARGET_DISPLAY,
    MODEL_SIZES,
)
from app.core.logger import get_logger
from app.core.pipeline import SubtitlePipeline

logger = get_logger("ui")


def _enable_high_dpi_awareness() -> None:
    """Enables per-monitor DPI awareness on Windows platforms if available."""
    if os.name == "nt":
        try:
            import ctypes
            try:
                ctypes.windll.shcore.SetProcessDpiAwareness(1)
            except Exception:
                ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


class MainWindow:
    """Tkinter / ttk modern desktop main window for Subtitle Maker."""

    def __init__(self, root: Optional[tk.Tk] = None):
        _enable_high_dpi_awareness()
        self.root = root or tk.Tk()
        self.root.title(APP_NAME)
        self.root.geometry("740x620")
        self.root.minsize(640, 480)

        self.pipeline = SubtitlePipeline()
        self._worker_thread: Optional[threading.Thread] = None
        self._is_processing: bool = False
        self._last_dir: Optional[str] = None
        self._last_output_dir: Optional[str] = None
        self._saved_original_path: Optional[str] = None
        self._saved_translated_path: Optional[str] = None
        self._detected_lang: Optional[str] = None
        self._target_lang_code: Optional[str] = None
        self._no_speech: bool = False
        self._target_matched_source: bool = False
        self._log_expanded: bool = True

        self._setup_style()
        self._setup_variables()
        self._build_ui()
        self._bind_protocols()

    def _setup_style(self) -> None:
        """Applies a clean, modern desktop card theme with vibrant accents."""
        self.style = ttk.Style(self.root)
        if "clam" in self.style.theme_names():
            self.style.theme_use("clam")

        # Color Palette
        self.bg_color = "#f4f6f9"
        self.card_bg = "#ffffff"
        self.border_color = "#e2e8f0"
        self.accent_blue = "#2563eb"
        self.accent_hover = "#1d4ed8"
        self.text_dark = "#0f172a"
        self.text_muted = "#64748b"

        self.root.configure(bg=self.bg_color)

        # Base frame styles
        self.style.configure("TFrame", background=self.bg_color)
        self.style.configure("Card.TFrame", background=self.card_bg, relief="solid", borderwidth=1)
        self.style.configure("CardInner.TFrame", background=self.card_bg)

        # Labels
        self.style.configure("TLabel", background=self.bg_color, font=("Segoe UI", 9), foreground=self.text_dark)
        self.style.configure("Card.TLabel", background=self.card_bg, font=("Segoe UI", 9), foreground=self.text_dark)
        self.style.configure("CardTitle.TLabel", background=self.card_bg, font=("Segoe UI", 10, "bold"), foreground=self.text_dark)
        self.style.configure("CardSub.TLabel", background=self.card_bg, font=("Segoe UI", 8), foreground=self.text_muted)
        self.style.configure("HeaderTitle.TLabel", background=self.bg_color, font=("Segoe UI", 14, "bold"), foreground=self.text_dark)
        self.style.configure("HeaderSub.TLabel", background=self.bg_color, font=("Segoe UI", 9), foreground=self.text_muted)

        # Primary Action Button (Accent.TButton)
        self.style.configure(
            "Accent.TButton",
            background=self.accent_blue,
            foreground="#ffffff",
            font=("Segoe UI", 9, "bold"),
            borderwidth=0,
            padding=(14, 6),
            relief="flat",
        )
        self.style.map(
            "Accent.TButton",
            background=[("disabled", "#cbd5e1"), ("pressed", "#1e40af"), ("active", self.accent_hover)],
            foreground=[("disabled", "#94a3b8")],
        )

        # Secondary / Outlined Button
        self.style.configure(
            "TButton",
            background="#ffffff",
            foreground="#1e293b",
            font=("Segoe UI", 9),
            borderwidth=1,
            bordercolor="#cbd5e1",
            padding=(10, 5),
            relief="flat",
        )
        self.style.map(
            "TButton",
            background=[("disabled", "#f8fafc"), ("pressed", "#e2e8f0"), ("active", "#f1f5f9")],
            foreground=[("disabled", "#94a3b8")],
            bordercolor=[("disabled", "#e2e8f0"), ("active", "#94a3b8")],
        )

        # Modern Progress Bar
        self.style.configure(
            "Modern.Horizontal.TProgressbar",
            troughcolor="#e2e8f0",
            background="#2563eb",
            bordercolor="#e2e8f0",
            lightcolor="#2563eb",
            darkcolor="#2563eb",
            thickness=8,
        )

        # Modern Entry & Combobox
        self.style.configure(
            "TEntry",
            fieldbackground="#ffffff",
            bordercolor="#cbd5e1",
            padding=5,
            font=("Segoe UI", 9),
        )
        self.style.configure(
            "TCombobox",
            fieldbackground="#ffffff",
            background="#f8fafc",
            bordercolor="#cbd5e1",
            padding=3,
            font=("Segoe UI", 9),
        )
        self.style.map(
            "TCombobox",
            fieldbackground=[("readonly", "#ffffff")],
            bordercolor=[("focus", self.accent_blue)],
        )

        # Modern Checkbutton
        self.style.configure(
            "TCheckbutton",
            background=self.card_bg,
            font=("Segoe UI", 9),
            foreground=self.text_dark,
        )

        # LabelFrame fallback
        self.style.configure(
            "TLabelframe",
            background=self.card_bg,
            bordercolor=self.border_color,
            relief="solid",
            borderwidth=1,
        )
        self.style.configure(
            "TLabelframe.Label",
            background=self.card_bg,
            font=("Segoe UI", 9, "bold"),
            foreground=self.text_dark,
        )

        # Status badge
        self.style.configure(
            "StatusBadge.TLabel",
            font=("Segoe UI", 8, "bold"),
            padding=(8, 3),
            relief="flat",
        )

    def _setup_variables(self) -> None:
        self.video_var = tk.StringVar()
        self.target_var = tk.StringVar(value=DEFAULT_TARGET_DISPLAY)
        self.model_var = tk.StringVar(value=DEFAULT_MODEL_SIZE)
        self.original_var = tk.BooleanVar(value=DEFAULT_SAVE_ORIGINAL)
        self.status_var = tk.StringVar(value="Ready. Select a video, audio, or subtitle file to begin.")
        self.video_var.trace_add("write", lambda *args: self._on_file_selection_changed())

    def _on_file_selection_changed(self) -> None:
        """Dynamically adapts UI controls when an SRT file is selected vs media file."""
        path = self.video_var.get().strip().lower()
        if path.endswith(".srt"):
            if not self._is_processing:
                self.start_btn.configure(text="Translate Subtitles")
                self.model_combo.configure(state="disabled")
                self.original_chk.configure(state="disabled")
                self.status_var.set("SRT file selected. Ready to translate directly.")
                self._update_status_badge("READY", "#e1e8ed", "#1a3b5c")
        else:
            if not self._is_processing:
                self.start_btn.configure(text="Create subtitles")
                self.model_combo.configure(state="readonly")
                self.original_chk.configure(state="normal")

    def _update_status_badge(self, text: str, bg: str = "#e1e8ed", fg: str = "#1a3b5c") -> None:
        """Updates the status badge text and color."""
        if hasattr(self, "status_badge"):
            self.status_badge.configure(text=text, background=bg, foreground=fg)

    def _build_ui(self) -> None:
        # Main layout container
        main_container = ttk.Frame(self.root, padding="14 12 14 12")
        main_container.pack(fill="both", expand=True)

        # 0. App Brand Header
        header_frame = ttk.Frame(main_container)
        header_frame.pack(fill="x", pady=(0, 10))

        title_box = ttk.Frame(header_frame)
        title_box.pack(side="left")
        ttk.Label(title_box, text=APP_NAME, style="HeaderTitle.TLabel").pack(anchor="w")
        ttk.Label(title_box, text="AI Speech-to-Text & Neural Subtitle Translation", style="HeaderSub.TLabel").pack(anchor="w")

        badge_box = ttk.Frame(header_frame)
        badge_box.pack(side="right", pady=4)
        ttk.Label(
            badge_box,
            text="OFFLINE • CPU INT8",
            font=("Segoe UI", 8, "bold"),
            background="#e2e8f0",
            foreground="#475569",
            padding=(8, 4),
        ).pack(side="right")

        # 1. Source Video / Subtitle Card
        source_frame = ttk.Frame(main_container, style="Card.TFrame", padding="12 10 12 12")
        source_frame.pack(fill="x", pady=(0, 10))
        source_frame.columnconfigure(1, weight=1)

        title_row = ttk.Frame(source_frame, style="CardInner.TFrame")
        title_row.grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 6))
        ttk.Label(title_row, text="Media & Subtitle Source", style="CardTitle.TLabel").pack(side="left")
        ttk.Label(title_row, text="— Select a video/audio file or existing .srt to translate directly", style="CardSub.TLabel").pack(side="left", padx=(8, 0))

        ttk.Label(source_frame, text="File path:", style="Card.TLabel").grid(row=1, column=0, sticky="w", padx=(0, 8))
        self.video_entry = ttk.Entry(source_frame, textvariable=self.video_var)
        self.video_entry.grid(row=1, column=1, sticky="ew", padx=(0, 8))
        self.browse_btn = ttk.Button(source_frame, text="Browse...", command=self._on_browse)
        self.browse_btn.grid(row=1, column=2, sticky="e")

        # 2. Options Card
        opts_frame = ttk.Frame(main_container, style="Card.TFrame", padding="12 10 12 12")
        opts_frame.pack(fill="x", pady=(0, 10))

        ttk.Label(opts_frame, text="Subtitle & Language Settings", style="CardTitle.TLabel").pack(anchor="w", pady=(0, 6))

        row1 = ttk.Frame(opts_frame, style="CardInner.TFrame")
        row1.pack(fill="x", pady=(0, 6))

        ttk.Label(row1, text="Subtitle language:", style="Card.TLabel").pack(side="left", padx=(0, 6))
        self.target_combo = ttk.Combobox(
            row1,
            textvariable=self.target_var,
            width=20,
            values=[f"{name} ({code})" for name, code in COMMON_TARGETS],
        )
        self.target_combo.pack(side="left", padx=(0, 20))

        ttk.Label(row1, text="Speech model quality:", style="Card.TLabel").pack(side="left", padx=(0, 6))
        self.model_combo = ttk.Combobox(
            row1,
            textvariable=self.model_var,
            width=12,
            values=MODEL_SIZES,
            state="readonly",
        )
        self.model_combo.pack(side="left")

        row2 = ttk.Frame(opts_frame, style="CardInner.TFrame")
        row2.pack(fill="x")
        self.original_chk = ttk.Checkbutton(
            row2,
            text="Also save the original-language subtitles (.en.srt)",
            variable=self.original_var,
        )
        self.original_chk.pack(anchor="w")

        # 3. Action Buttons & Progress Card
        action_frame = ttk.Frame(main_container, style="Card.TFrame", padding="12 10 12 12")
        action_frame.pack(fill="x", pady=(0, 10))

        buttons_row = ttk.Frame(action_frame, style="CardInner.TFrame")
        buttons_row.pack(fill="x", pady=(0, 8))

        self.start_btn = ttk.Button(buttons_row, text="Create subtitles", command=self._on_start, style="Accent.TButton")
        self.start_btn.pack(side="left", padx=(0, 8))

        self.cancel_btn = ttk.Button(buttons_row, text="Cancel", command=self._on_cancel, state="disabled")
        self.cancel_btn.pack(side="left", padx=(0, 8))

        self.open_folder_btn = ttk.Button(
            buttons_row,
            text="Open Folder",
            command=self._on_open_folder,
            state="disabled",
        )
        self.open_folder_btn.pack(side="left", padx=(0, 8))

        self.edit_btn = ttk.Button(
            buttons_row,
            text="Review & Edit Subtitles...",
            command=self._on_open_editor,
            state="normal",
        )
        self.edit_btn.pack(side="left")

        self.progress_bar = ttk.Progressbar(action_frame, style="Modern.Horizontal.TProgressbar", mode="determinate", maximum=100)
        self.progress_bar.pack(fill="x", pady=(0, 6))

        # Status indicator row with badge and message
        status_row = ttk.Frame(action_frame, style="CardInner.TFrame")
        status_row.pack(fill="x")

        self.status_badge = ttk.Label(
            status_row,
            text="READY",
            style="StatusBadge.TLabel",
            background="#e2e8f0",
            foreground="#1e293b",
        )
        self.status_badge.pack(side="left", padx=(0, 8))

        self.status_label = ttk.Label(
            status_row,
            textvariable=self.status_var,
            style="Card.TLabel",
        )
        self.status_label.pack(side="left", fill="x", expand=True)

        # 4. Diagnostic Log Console
        log_frame = ttk.Frame(main_container, style="Card.TFrame", padding="12 10 12 10")
        log_frame.pack(fill="both", expand=True)

        log_top = ttk.Frame(log_frame, style="CardInner.TFrame")
        log_top.pack(fill="x", pady=(0, 6))

        ttk.Label(log_top, text="Activity Log", style="CardTitle.TLabel").pack(side="left")

        self.clear_log_btn = ttk.Button(log_top, text="Clear", command=self._on_clear_log, width=7)
        self.clear_log_btn.pack(side="right")

        self.toggle_log_btn = ttk.Button(log_top, text="▲ Compact", command=self._toggle_log_view, width=10)
        self.toggle_log_btn.pack(side="right", padx=(0, 6))

        self.log_box = scrolledtext.ScrolledText(
            log_frame,
            height=6,
            state="disabled",
            wrap="word",
            font=("Consolas", 9),
            bg="#181825",
            fg="#cdd6f4",
            insertbackground="#ffffff",
            relief="flat",
            bd=0,
            padx=8,
            pady=6,
        )
        self.log_box.pack(fill="both", expand=True)

    def _on_clear_log(self) -> None:
        """Clears the console log viewer."""
        self.log_box.configure(state="normal")
        self.log_box.delete("1.0", "end")
        self.log_box.configure(state="disabled")

    def _toggle_log_view(self) -> None:
        """Toggles between compact and expanded log views."""
        if self._log_expanded:
            self.log_box.configure(height=3)
            self.toggle_log_btn.configure(text="▼ Expand")
            self._log_expanded = False
        else:
            self.log_box.configure(height=8)
            self.toggle_log_btn.configure(text="▲ Compact")
            self._log_expanded = True

    def _bind_protocols(self) -> None:
        self.root.protocol("WM_DELETE_WINDOW", self._on_closing)

    def _on_browse(self) -> None:
        initialdir = self._last_dir or (
            os.path.dirname(self.video_var.get().strip())
            if self.video_var.get().strip() and os.path.exists(os.path.dirname(self.video_var.get().strip()))
            else None
        )
        path = filedialog.askopenfilename(
            title="Choose a video, audio, or subtitle file",
            initialdir=initialdir,
            filetypes=[
                ("All Supported Files", "*.mp4 *.mkv *.avi *.mov *.webm *.mp3 *.wav *.m4a *.srt"),
                ("Video/Audio files", "*.mp4 *.mkv *.avi *.mov *.webm *.mp3 *.wav *.m4a"),
                ("SRT Subtitles", "*.srt"),
                ("All files", "*.*"),
            ],
        )
        if path:
            self.video_var.set(path)
            self._last_dir = os.path.dirname(path)
            self._last_output_dir = self._last_dir
            self._on_file_selection_changed()

    def _extract_target_code(self) -> str:
        target = self.target_var.get().strip()
        if "(" in target and target.endswith(")"):
            return target[target.rindex("(") + 1 : -1]
        return target

    def append_log(self, msg: str) -> None:
        """Thread-safe log message appending."""
        self.log_box.configure(state="normal")
        self.log_box.insert("end", str(msg) + "\n")
        self.log_box.see("end")
        self.log_box.configure(state="disabled")

    def _handle_log_message(self, msg: str) -> None:
        """Dispatches log message to log viewer and extracts progress/status signals."""
        self.append_log(msg)

        msg_str = str(msg)

        # Milestone: Model loading
        if "Loading speech model" in msg_str:
            self.status_var.set("Loading speech model into memory...")
            self.progress_bar["value"] = 5
            self._update_status_badge("LOADING", "#fff3cd", "#856404")
        # Milestone: Listening & transcribing
        elif "Listening to the video and transcribing..." in msg_str:
            self.status_var.set("Listening to the video and transcribing...")
            self.progress_bar["value"] = 10
            self._update_status_badge("TRANSCRIBING", "#d4edda", "#155724")
        # Milestone: Language detected
        elif "Detected spoken language:" in msg_str:
            lang_match = re.search(r"Detected spoken language:\s*([a-zA-Z_\-]+)", msg_str)
            if lang_match:
                self._detected_lang = lang_match.group(1)
                self.status_var.set(f"Detected spoken language: '{self._detected_lang}'. Transcribing...")
                self._update_status_badge("TRANSCRIBING", "#d4edda", "#155724")
        # Progress: Transcription percentage (10% - 100%)
        elif "transcription" in msg_str and "%" in msg_str:
            pct_match = re.search(r"transcription\s+(\d+)%", msg_str)
            if pct_match:
                pct = int(pct_match.group(1))
                # Scale transcription progress: 10% to 65% of overall pipeline
                mapped_val = 10 + int(pct * 0.55)
                self.progress_bar["value"] = mapped_val
                self.status_var.set(f"Transcribing speech ({pct}%)...")
                self._update_status_badge("TRANSCRIBING", "#d4edda", "#155724")
        # Milestone: Original subtitles saved
        elif "Saved original subtitles:" in msg_str:
            orig_match = re.search(r"Saved original subtitles:\s*(.+)", msg_str)
            if orig_match:
                self._saved_original_path = orig_match.group(1).strip()
                self._last_output_dir = os.path.dirname(self._saved_original_path)
                self.progress_bar["value"] = 68
        # Milestone: Translation preparation
        elif "Checking offline translation pack" in msg_str or "Downloading offline translation pack" in msg_str:
            self.status_var.set("Preparing translation package...")
            self.progress_bar["value"] = 70
            self._update_status_badge("TRANSLATING", "#d1ecf1", "#0c5460")
        # Progress: Translation line count
        elif "translation" in msg_str and "lines" in msg_str:
            lines_match = re.search(r"translation\s+(\d+)/(\d+)\s+lines", msg_str)
            if lines_match:
                cur = int(lines_match.group(1))
                total = int(lines_match.group(2))
                ratio = cur / max(total, 1)
                mapped_val = 70 + int(ratio * 28)
                self.progress_bar["value"] = mapped_val
                self.status_var.set(f"Translating subtitles ({cur}/{total} lines)...")
                self._update_status_badge("TRANSLATING", "#d1ecf1", "#0c5460")
        # Milestone: Finished translated subtitle
        elif "Done! Subtitle file:" in msg_str:
            done_match = re.search(r"Done! Subtitle file:\s*(.+)", msg_str)
            if done_match:
                self._saved_translated_path = done_match.group(1).strip()
                self._last_output_dir = os.path.dirname(self._saved_translated_path)
                self.progress_bar["value"] = 100
                self._update_status_badge("DONE", "#c3e6cb", "#155724")
        # Milestone: Edge cases
        elif "No speech detected in this video" in msg_str:
            self._no_speech = True
            self.status_var.set("No speech detected in video.")
            self._update_status_badge("NO SPEECH", "#f8d7da", "#721c24")
        elif "Target language matches the video" in msg_str:
            self._target_matched_source = True
            self.status_var.set("Target matches spoken language; translation not required.")
            self.progress_bar["value"] = 100
            self._update_status_badge("DONE", "#c3e6cb", "#155724")
        elif "Process cancelled." in msg_str:
            self.status_var.set("Process cancelled.")
            self._update_status_badge("CANCELLED", "#fff3cd", "#856404")

    def _set_processing_state(self, is_processing: bool) -> None:
        """Locks or unlocks input controls based on background worker state."""
        self._is_processing = is_processing
        if is_processing:
            self.start_btn.configure(state="disabled")
            self.cancel_btn.configure(state="normal")
            self.open_folder_btn.configure(state="disabled")
            self.edit_btn.configure(state="disabled")
            self.video_entry.configure(state="disabled")
            self.browse_btn.configure(state="disabled")
            self.target_combo.configure(state="disabled")
            self.model_combo.configure(state="disabled")
            self.original_chk.configure(state="disabled")
        else:
            self.start_btn.configure(state="normal")
            self.cancel_btn.configure(state="disabled")
            self.edit_btn.configure(state="normal")
            self.video_entry.configure(state="normal")
            self.browse_btn.configure(state="normal")
            self.target_combo.configure(state="normal")
            self.model_combo.configure(state="readonly")
            self.original_chk.configure(state="normal")

            # Enable open folder button if a valid output directory was determined
            if self._last_output_dir and os.path.isdir(self._last_output_dir):
                self.open_folder_btn.configure(state="normal")

    def _on_start(self) -> None:
        video_path = self.video_var.get().strip()
        if not video_path:
            messagebox.showwarning("No Video Selected", "Please select a video or audio file first.")
            return

        if not os.path.exists(video_path):
            messagebox.showerror("File Not Found", f"The specified file does not exist:\n{video_path}")
            return

        # Reset run state
        self._set_processing_state(True)
        self.progress_bar["value"] = 0
        self.status_var.set("Starting subtitle generation pipeline...")
        self._saved_original_path = None
        self._saved_translated_path = None
        self._detected_lang = None
        self._no_speech = False
        self._target_matched_source = False
        self._target_lang_code = self._extract_target_code()
        self._last_output_dir = os.path.dirname(os.path.abspath(video_path))

        # Clear log box
        self.log_box.configure(state="normal")
        self.log_box.delete("1.0", "end")
        self.log_box.configure(state="disabled")

        # Explicitly reset cancellation token prior to launching new worker
        self.pipeline.reset_cancellation()
        self._worker_thread = threading.Thread(target=self._worker, daemon=True)
        self._worker_thread.start()

    def _on_cancel(self) -> None:
        """Handles user clicking the Cancel button."""
        if self._is_processing:
            self.cancel_btn.configure(state="disabled")
            self.status_var.set("Cancelling process... Please wait.")
            self.append_log("Cancellation requested by user...")
            self.pipeline.cancel()

    def _on_open_folder(self) -> None:
        """Opens the output directory in Windows Explorer or system file manager."""
        folder = self._last_output_dir
        if not folder and self.video_var.get().strip():
            candidate = os.path.dirname(os.path.abspath(self.video_var.get().strip()))
            if os.path.isdir(candidate):
                folder = candidate

        if folder and os.path.isdir(folder):
            try:
                if os.name == "nt":
                    os.startfile(folder)
                else:
                    import subprocess
                    cmd = "xdg-open" if sys.platform.startswith("linux") else "open"
                    subprocess.Popen([cmd, folder])
            except Exception as e:
                logger.warning("Could not open directory %s: %s", folder, e)
                messagebox.showwarning("Open Folder Failed", f"Could not open directory:\n{folder}\n\n{e}")
        else:
            messagebox.showinfo("No Directory", "Output directory is not available.")

    def _on_open_editor(self) -> None:
        """Opens the SubtitleEditorWindow for review and in-place correction."""
        from app.services.subtitles.srt_service import read_srt, write_srt
        from app.ui.components.subtitle_editor import SubtitleEditorWindow

        tracks: Dict[str, Dict[str, Any]] = {}

        # 1. Check generated translated subtitles
        if self._saved_translated_path and os.path.exists(self._saved_translated_path):
            tgt_label = f"Translated ({self._target_lang_code or 'Target'})"
            try:
                tracks[tgt_label] = {
                    "segments": read_srt(self._saved_translated_path),
                    "file_path": self._saved_translated_path,
                }
            except Exception as e:
                logger.warning("Could not read translated SRT for editor: %s", e)

        # 2. Check generated original subtitles
        if self._saved_original_path and os.path.exists(self._saved_original_path):
            src_label = f"Original ({self._detected_lang or 'Source'})"
            try:
                tracks[src_label] = {
                    "segments": read_srt(self._saved_original_path),
                    "file_path": self._saved_original_path,
                }
            except Exception as e:
                logger.warning("Could not read original SRT for editor: %s", e)

        # 3. If no generated tracks, allow opening any SRT file
        if not tracks:
            path = filedialog.askopenfilename(
                title="Select a Subtitle File (.srt) to Review and Edit",
                filetypes=[("SRT Subtitles", "*.srt"), ("All Files", "*.*")],
                parent=self.root,
            )
            if path and os.path.exists(path):
                try:
                    tracks[os.path.basename(path)] = {
                        "segments": read_srt(path),
                        "file_path": path,
                    }
                except Exception as e:
                    messagebox.showerror("Error Reading SRT", f"Could not parse subtitle file:\n{e}", parent=self.root)
                    return
            else:
                return

        def _save_track_to_disk(track_name: str, segments: List[Dict[str, Any]]) -> None:
            """Persists committed editor changes for a track back to its SRT file."""
            file_path = tracks.get(track_name, {}).get("file_path")
            if not file_path:
                logger.warning("Editor save skipped: no file path for track '%s'", track_name)
                messagebox.showwarning(
                    "Save Failed",
                    f"No file path is associated with track '{track_name}'.",
                    parent=self.root,
                )
                return

            try:
                write_srt(segments, file_path)
            except Exception as e:
                logger.exception(
                    "Could not save subtitle track '%s' to %s", track_name, file_path
                )
                messagebox.showerror(
                    "Save Failed",
                    f"Could not write subtitle file:\n{file_path}\n\n{e}",
                    parent=self.root,
                )
                return

            logger.info(
                "Saved subtitle track '%s' (%d segments) to %s",
                track_name,
                len(segments),
                file_path,
            )
            self.append_log(f"Saved editor changes: {file_path}")

        editor_win = SubtitleEditorWindow(
            parent=self.root,
            tracks=tracks,
            on_save_callback=_save_track_to_disk,
        )
        editor_win.focus_set()

    def _on_closing(self) -> None:
        """Handles window closing event with graceful worker shutdown confirmation."""
        if self._is_processing and self._worker_thread and self._worker_thread.is_alive():
            if messagebox.askyesno(
                "Process Running",
                "Subtitle generation is currently in progress.\n\nDo you want to cancel the job and exit?",
                parent=self.root,
            ):
                self.pipeline.cancel()
                self.root.destroy()
        else:
            self.root.destroy()

    def _worker(self) -> None:
        try:
            target = self._target_lang_code or self._extract_target_code()
            video_path = self.video_var.get().strip()
            model_size = self.model_var.get()
            save_original = self.original_var.get()

            # Direct SRT translation bypass
            if video_path.lower().endswith(".srt"):
                from app.services.subtitles.srt_service import read_srt, unique_path, write_srt
                from app.services.translation.opus_service import OpusTranslationService
                from app.services.translation import translate as general_translate

                logger.info("Direct SRT translation started: %s -> %s", video_path, target)
                self.root.after(0, self.status_var.set, f"Reading SRT subtitle file: {os.path.basename(video_path)}")
                self.root.after(0, self.append_log, f"Reading SRT subtitles: {video_path}")
                self.root.after(0, self._update_status_badge, "LOADING", "#fff3cd", "#856404")
                segments = read_srt(video_path)

                if self.pipeline.is_cancelled():
                    self.root.after(0, self._on_worker_completed, None)
                    return

                self.root.after(0, self.progress_bar.configure, {"value": 20})
                self.root.after(0, self.status_var.set, f"Translating {len(segments)} segments to '{target}'...")
                self.root.after(0, self._update_status_badge, "TRANSLATING", "#d1ecf1", "#0c5460")

                if target == "ar":
                    translated_segments = OpusTranslationService.translate(
                        segments,
                        log=lambda m: self.root.after(0, self._handle_log_message, m),
                        cancel_check=self.pipeline.is_cancelled,
                    )
                else:
                    translated_segments = general_translate(
                        segments,
                        src_lang="en",
                        target_lang=target,
                        log=lambda m: self.root.after(0, self._handle_log_message, m),
                        cancel_check=self.pipeline.is_cancelled,
                    )

                base_no_ext = os.path.splitext(video_path)[0]
                if base_no_ext.endswith(".en"):
                    base_no_ext = base_no_ext[:-3]
                out_path = unique_path(f"{base_no_ext}.{target}.srt")
                write_srt(translated_segments, out_path)
                self._saved_translated_path = out_path
                self._last_output_dir = os.path.dirname(os.path.abspath(out_path))
                self.root.after(0, self.append_log, f"Done! Subtitle file: {out_path}")
                self.root.after(0, self._on_worker_completed, out_path)
                return

            logger.info("Worker thread started for video: %s (target: %s)", video_path, target)

            out = self.pipeline.run(
                video_path=video_path,
                target=target,
                model_size=model_size,
                save_original=save_original,
                log=lambda m: self.root.after(0, self._handle_log_message, m),
                source_lang=getattr(self, "source_lang", None),
            )

            self.root.after(0, self._on_worker_completed, out)
        except Exception as e:
            logger.exception("Error occurred during subtitle creation: %s", e)
            self.root.after(0, self._on_worker_error, e)
        finally:
            self.root.after(0, self._set_processing_state, False)

    def _on_worker_completed(self, out: Optional[str]) -> None:
        """Handles completion feedback on the main Tkinter thread."""
        if self.pipeline.is_cancelled():
            self.status_var.set("Process cancelled.")
            self.progress_bar["value"] = 0
            self._update_status_badge("CANCELLED", "#fff3cd", "#856404")
            messagebox.showinfo("Cancelled", "Subtitle creation was cancelled by the user.")
            return

        if self._no_speech:
            self.status_var.set("No speech detected in this video.")
            self.progress_bar["value"] = 0
            self._update_status_badge("NO SPEECH", "#f8d7da", "#721c24")
            messagebox.showwarning("No Speech Detected", "No speech was detected in this video file.")
            return

        if self._target_matched_source:
            self.status_var.set("Completed (translation not required).")
            self.progress_bar["value"] = 100
            self._update_status_badge("DONE", "#c3e6cb", "#155724")
            msg = "Spoken language matches the selected target language.\nTranslation was not required."
            if self._saved_original_path:
                msg += f"\n\nSaved subtitle file:\n• {self._saved_original_path}"
            messagebox.showinfo("Done", msg)
            return

        final_out = out or self._saved_translated_path
        if final_out:
            self.status_var.set("Completed successfully!")
            self.progress_bar["value"] = 100
            self._update_status_badge("DONE", "#c3e6cb", "#155724")
            saved_lines = []
            if self._saved_original_path:
                src_label = self._detected_lang or "original"
                saved_lines.append(f"• Original ({src_label}):\n  {self._saved_original_path}")
            if final_out:
                tgt_label = self._target_lang_code or "translated"
                saved_lines.append(f"• Translated ({tgt_label}):\n  {final_out}")

            summary = "Subtitles created successfully!\n\nSaved files:\n" + "\n\n".join(saved_lines)
            messagebox.showinfo("Done", summary)

    def _on_worker_error(self, error: Exception) -> None:
        """Handles uncaught worker exceptions on the main thread."""
        self.status_var.set(f"Error: {error}")
        self.progress_bar["value"] = 0
        self._update_status_badge("ERROR", "#f8d7da", "#721c24")
        self.append_log(f"Error: {error}")
        messagebox.showerror("Subtitle Creation Error", str(error))

    def run(self) -> None:
        """Starts the Tkinter event loop."""
        self.root.mainloop()


def launch_gui() -> None:
    """Launches the windowed desktop application."""
    app = MainWindow()
    app.run()
