# Subtitle Maker (Study Companion)

An offline-first desktop application for Windows that automatically transcribes and translates foreign-language educational videos into synchronized subtitles (.srt).

---

## Key Features

- **Offline-First & Private:** All transcription and translation runs entirely on your local machine. No media or transcripts ever leave your computer.
- **Accurate Speech Recognition:** Powered by Faster-Whisper (CPU int8 inference with voice activity detection).
- **Offline Machine Translation:** English → Arabic is served by a distilled **OPUS-MT** model (CTranslate2, INT8 CPU inference) refined by a technical glossary. Every other language pair — and any OPUS fallback — uses **Argos Translate**, translating directly or pivoting through English.
- **Dual Subtitle Output:** Automatically saves original-language subtitles alongside translated subtitles for easy reference in VLC.
- **Modern Clean Architecture:** Clean separation of UI, transcription, translation, and subtitle formatting services.

---

## Project Structure

```
subtitle-tool/
├── .github/workflows/ci.yml        # CI: installs pinned deps and runs the suite
├── app/
│   ├── main.py                     # Primary entry point (CLI and GUI dispatcher)
│   ├── core/
│   │   ├── config.py               # Centralized configuration and defaults
│   │   ├── logger.py               # Rotating file logging (app.log)
│   │   └── pipeline.py             # Orchestrator with cancellation support
│   ├── services/
│   │   ├── transcription/
│   │   │   └── whisper_service.py  # Faster-Whisper ASR service with model caching
│   │   ├── translation/
│   │   │   ├── argos_service.py    # Argos routing (direct & pivot) + functional router
│   │   │   ├── opus_service.py     # Primary OPUS-MT English → Arabic engine
│   │   │   └── glossary.py         # Technical glossary / Arabic refinement rules
│   │   └── subtitles/
│   │       └── srt_service.py      # Timestamp math, unique paths, and SRT writing
│   ├── ui/
│   │   ├── main_window.py          # Tkinter desktop UI
│   │   └── components/
│   │       └── subtitle_editor.py  # Review/edit window that saves edits to disk
│   └── utils/                      # Helper utilities
├── tests/                          # Automated unit and integration test suite
│   ├── test_glossary.py
│   ├── test_imports_and_compat.py
│   ├── test_opus_translation_service.py
│   ├── test_pipeline.py
│   ├── test_srt_service.py
│   ├── test_subtitle_editor.py
│   ├── test_transcription_service.py
│   ├── test_translation_service.py
│   └── test_ui.py
├── subtitle_tool.py                # Backward-compatible legacy facade
├── LICENSE                         # MIT license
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

All 96 automated tests run locally. Most use isolated mocks and need no model downloads; the OPUS-MT engine tests fetch the ~85 MB INT8 model once and reuse the local cache.

---

## Diagnostic Logs

All runtime events, warnings, and errors are saved with timestamps and component context to `app.log` in the project root.

---

## Continuous Integration

Every push and pull request to `main` runs the full test suite on Windows with the
pinned Python 3.10 dependency set (`.github/workflows/ci.yml`):
```bash
python -m unittest discover -s tests -v
```

---

## License

Released under the [MIT License](LICENSE).

The bundled English → Arabic OPUS-MT model is distributed under
CC-BY-4.0 by its original authors; see the model repository for attribution.
