# Subtitle Maker (Study Companion)

An offline-first desktop application for Windows that automatically transcribes and translates foreign-language educational videos into synchronized subtitles (.srt).

---

## Key Features

- **Offline-First & Private:** All transcription and translation runs entirely on your local machine. No media or transcripts ever leave your computer.
- **Accurate Speech Recognition:** Powered by Faster-Whisper (CPU int8 inference with voice activity detection).
- **Offline Machine Translation:** Powered by Argos Translate, translating directly or pivoting via English to Arabic, Spanish, French, German, and more.
- **Dual Subtitle Output:** Automatically saves original-language subtitles alongside translated subtitles for easy reference in VLC.
- **Modern Clean Architecture:** Clean separation of UI, transcription, translation, and subtitle formatting services.

---

## Project Structure

```
subtitle-tool/
├── app/
│   ├── main.py                     # Primary entry point (CLI and GUI dispatcher)
│   ├── core/
│   │   ├── config.py               # Centralized configuration and defaults
│   │   ├── logger.py               # Rotating file logging (app.log)
│   │   └── pipeline.py             # Pipeline orchestrator with cancellation support
│   ├── services/
│   │   ├── transcription/
│   │   │   └── whisper_service.py  # Faster-Whisper ASR service with model caching
│   │   ├── translation/
│   │   │   └── argos_service.py    # Argos Translate service (direct & pivot routing)
│   │   └── subtitles/
│   │       └── srt_service.py      # Timestamp math, unique paths, and SRT writing
│   ├── ui/
│   │   ├── main_window.py          # Tkinter desktop UI
│   │   └── components/             # Reusable UI components
│   └── utils/                      # Helper utilities
├── tests/                          # Automated unit and integration test suite
│   ├── test_srt_service.py
│   ├── test_transcription_service.py
│   ├── test_translation_service.py
│   ├── test_pipeline.py
│   └── test_imports_and_compat.py
├── subtitle_tool.py                # Backward-compatible legacy facade
├── AUDIT_REPORT.md                 # Complete architectural audit
├── PHASE_1_REPORT.md               # Phase 1 refactoring verification report
├── requirements.txt                # Pinned dependencies
├── setup.bat                       # One-time virtual environment installer
├── run.bat                         # Desktop application launcher
└── README.txt                      # Arabic user guide
```

---

## Usage

### 1. Graphical Interface (Default)

Double-click `run.bat` or run from terminal:
```bash
python subtitle_tool.py
```
or via the modular package:
```bash
python -m app.main
```

### 2. Command Line Interface (CLI)

```bash
python subtitle_tool.py --video "lecture.mp4" --target ar --model small
```
or:
```bash
python -m app.main --video "lecture.mp4" --target ar --model small
```

#### CLI Options:
- `--video VIDEO`: Path to video/audio file.
- `--target TARGET`: Target language code (default: `ar`).
- `--model {tiny,base,small,medium}`: Model size (default: `small`).
- `--no-original`: Do not save original-language subtitles.

---

## Running Automated Tests

Run the test suite using Python's standard `unittest` framework:
```bash
python -m unittest discover -s tests -v
```

All 27 automated tests run locally using isolated mocks and do not require downloading multi-gigabyte models.

---

## Diagnostic Logs

All runtime events, warnings, and errors are saved with timestamps and component context to `app.log` in the project root.
