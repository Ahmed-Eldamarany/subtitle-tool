# Technical Audit & Architectural Blueprint: Subtitle Maker (Study Companion)

**Date:** November 25, 2026  
**Auditor:** Senior Python Software Architect & Desktop Application Engineer  
**Project:** Subtitle Maker (Desktop Video Study Companion)  
**Target Platform:** Windows 10 / 11 (64-bit)  
**Status:** Audit Completed — Implementation Halted Awaiting Review

---

## Table of Contents
1. [Executive Summary & Audit Scope](#1-executive-summary--audit-scope)
2. [Codebase Inventory & File-by-File Analysis](#2-codebase-inventory--file-by-file-analysis)
3. [Forensic Analysis of Existing Functionality](#3-forensic-analysis-of-existing-functionality)
4. [Problems, Bottlenecks, and Engineering Risks](#4-problems-bottlenecks-and-engineering-risks)
5. [Target Architecture: Modular Study Companion](#5-target-architecture-modular-study-companion)
6. [Phased Development Roadmap (Phases 1 to 9)](#6-phased-development-roadmap-phases-1-to-9)
7. [Technology Stack & Dependency Evaluation](#7-technology-stack--dependency-evaluation)
8. [Audit Synthesis & Immediate Next Steps](#8-audit-synthesis--immediate-next-steps)

---

## 1. Executive Summary & Audit Scope

### 1.1 Context and Vision
The **Subtitle Maker** project is an offline-first Python desktop utility created to assist learners in studying foreign-language educational and technical videos. Its ultimate vision is to become a complete **Video Study Companion**, offering:
- Offline automatic speech recognition (ASR)
- Original-language subtitles
- High-fidelity Arabic translated subtitles
- Synchronized bilingual subtitles (stacked English/Arabic)
- Preservation and highlighting of domain-specific technical terminology
- Extraction of technical vocabulary lists with timestamps and Arabic contextual explanations
- Interactive in-app subtitle and vocabulary editing
- Versatile multi-format exports (SRT, VTT, ASS, TXT, and PDF study guides)
- 100% local, privacy-respecting, offline execution on Windows laptops

### 1.2 Audit Scope & Rules
Pursuant to architectural directives:
- **Zero destructive actions:** No files have been rewritten, deleted, or dependencies modified.
- **Strict verification:** Code was audited line-by-line rather than assuming features function as intended.
- **Goal:** Uncover architectural bottlenecks, latent edge-case bugs, translation limitations, and platform risks, then chart a safe, modular 9-phase evolutionary roadmap.

---

## 2. Codebase Inventory & File-by-File Analysis

The existing repository consists of 5 files in `e:\ahmed\subtitle-tool`:

| File Name | Size (Bytes) | Lines | Primary Responsibility |
| :--- | :--- | :--- | :--- |
| `subtitle_tool.py` | 9,598 | 281 | Monolithic entry point: CLI, Tkinter GUI, Faster-Whisper transcription, Argos translation, and SRT writer. |
| `requirements.txt` | 1,444 | 78 | Exact pinned package versions for Python 3.10 (64-bit). |
| `setup.bat` | 1,970 | 61 | Windows installation script: validates Python version, creates `.venv`, upgrades pip, installs packages. |
| `run.bat` | 211 | 7 | Windows launcher: checks `.venv`, runs `subtitle_tool.py` via `pythonw.exe` without console. |
| `README.txt` | 3,841 | 57 | Arabic end-user manual explaining prerequisite setup, run steps, hardware tips, and troubleshooting. |

---

### 2.1 File-by-File Detailed Inspection

#### `subtitle_tool.py` (281 lines)
- **Lines 19–40 (Constants & Configurations):**
  - Defines `COMMON_TARGETS` (10 language pairs: Arabic, English, French, German, Spanish, Turkish, Italian, Portuguese, Russian, Chinese).
  - Hardcodes `MODEL_SIZES = ["tiny", "base", "small", "medium"]`.
- **Lines 44–50 (`fmt_ts`):**
  - Converts seconds (`float`) into SRT timestamp string (`HH:MM:SS,mmm`).
  - Algorithm uses standard integer division and modulus (`divmod`), accurately producing 3-digit comma-separated milliseconds.
- **Lines 52–60 (`unique_path`):**
  - Prevents overwriting files by probing for `.{i}.srt`.
  - *Defect:* Splits by standard extension (`.srt`), transforming `video.en.srt` into `video.en.1.srt`. Video players like VLC auto-load subtitles matching `<video>.<lang>.srt` or `<video>.srt`. Adding numbers between language code and extension breaks automatic media player matching.
- **Lines 63–70 (`write_srt`):**
  - Simple file writer creating sequential numbering, timestamp line, stripped text, and blank line.
  - *Defect:* Does not handle max line lengths (characters per line, CPL), line splitting, or maximum duration limits.
- **Lines 72–92 (`transcribe`):**
  - Imports `WhisperModel` inside function scope.
  - Initializes `WhisperModel(model_size, device="cpu", compute_type="int8")`.
  - Sets `vad_filter=True, beam_size=5`.
  - Iterates over generator returned by `model.transcribe(video_path)`.
  - Calculates percentage progress based on segment end timestamp relative to audio duration.
  - Returns `segments` (list of dicts `{"start", "end", "text"}`) and `info.language`.
- **Lines 94–118 (`install_pack`):**
  - Checks installed Argos Translate packages.
  - If missing, attempts to update index via internet (`argostranslate.package.update_package_index()`), search available packages, download, and install.
  - *Risk:* Fails hard without clear user diagnostic if executed in an offline environment without previously installed packs.
- **Lines 120–147 (`translate_local`):**
  - Translates list of segments sequentially.
  - Attempts direct pair; if unavailable, attempts pivot translation via English (`source -> en -> target`).
  - Loops line-by-line: `seg["text"] = one(seg["text"])`.
  - Mutates `segments` list in place.
- **Lines 149–171 (`run`):**
  - Pipeline coordinator: transcribes -> saves original (if requested) -> checks if `target == source` -> translates -> writes translated SRT.
- **Lines 175–264 (`launch_gui`):**
  - Tkinter interface (`root.geometry("560x430")`).
  - Controls: Video path entry + Browse button, Subtitle language combobox, Quality combobox, "Also save original" checkbutton, ScrolledText log box, "Create subtitles" button.
  - Spawns background worker thread via `threading.Thread(target=worker, daemon=True)`.
  - Marshals logs and message boxes back to Tkinter event loop using `root.after(0, ...)`.
- **Lines 266–281 (`main`):**
  - Standard `argparse` CLI entry point. If `--video` provided, runs headless CLI; otherwise calls `launch_gui()`.

---

#### `requirements.txt` (78 packages)
- Heavily pinned dependency list centered around:
  - `faster-whisper==1.2.1` (which pulls `ctranslate2==4.9.1`, `onnxruntime==1.23.2`, `av==17.1.0`, `tokenizers==0.23.3`, `huggingface-hub==2.4.0`)
  - `argostranslate==1.11.0` (which pulls `sentencepiece==0.2.3`, `sacremoses==0.1.1`, `stanza==1.10.1`)
  - `torch==2.1.0`
  - Deep secondary dependency tree (`spacy==3.8.18`, `thinc==8.3.14`, `blis==1.3.4`, `pydantic==2.14.4`, `scipy`/`numpy==1.26.4`)
- **Critique:** Contains redundant and bloated NLP packages (such as full SpaCy and Stanza) dragged in by Argos sub-dependencies, resulting in an environment exceeding 3–4 GB on disk.

---

#### `setup.bat` (61 lines)
- Checks if `python` exists in `PATH`.
- Runs version validation script:
  ```bat
  python -c "import sys; v=sys.version_info; sys.exit(0 if (v[:2]==(3,10) and sys.maxsize>2**32) else 1)"
  ```
- Creates a virtual environment at `%~dp0.venv`.
- Upgrades `pip` and executes `pip install -r requirements.txt`.
- **Critique:** Strictly rejects any Python other than 64-bit 3.10. If the user has Python 3.11, 3.12, or 3.14 (the active host system version), installation aborts with an error directing them to install Python 3.10.11. It does not test whether the system `py` launcher has a compatible Python version registered (`py -3.10`).

---

#### `run.bat` (7 lines)
- Validates `%~dp0.venv\Scripts\pythonw.exe`.
- Launches application detached using `start "" "%~dp0.venv\Scripts\pythonw.exe" "%~dp0subtitle_tool.py"`.
- **Critique:** `pythonw.exe` suppresses standard out and standard error. If a critical C-extension import crash occurs (e.g. missing MSVC C++ runtime DLLs `msvcp140.dll` or `vcomp140.dll` needed by PyTorch/CTranslate2), the program dies instantaneously with zero user feedback or error logs.

---

#### `README.txt` (57 lines)
- Clear, well-structured Arabic guide for non-technical users.
- Highlights:
  - Prerequisite of Python 3.10.11 64-bit.
  - Explains that the first run requires internet to fetch speech weights and Argos translation packages, after which it operates offline.
  - Warns that machine translation may falter on technical terminology and advises consulting original English subtitles (`.en.srt`).
  - Instructs VLC drag-and-drop subtitle usage.

---

## 3. Forensic Analysis of Existing Functionality

```
[User Interface (Tkinter)]
         │
         ▼
[Worker Thread (daemon)]
         │
         ├───► faster_whisper.WhisperModel (int8, CPU) ───► Transcribe Audio
         │                                                        │
         │                                                        ▼
         │                                              info.language + segments
         │                                                        │
         ├───► write_srt() ─────────────────────────────► [video.en.srt]
         │
         ├───► argostranslate (sentence-by-sentence) ────► Translate Text
         │                                                        │
         │                                                        ▼
         │                                              translated segments
         │                                                        │
         └───► write_srt() ─────────────────────────────► [video.ar.srt]
```

### 3.1 Current Application Workflow
1. User starts `run.bat` -> launches Tkinter GUI.
2. User selects media file (`.mp4`, `.mkv`, `.mp3`, `.wav`, etc.).
3. User selects target language (defaults to Arabic `ar`) and model size (defaults to `small`).
4. User clicks **"Create subtitles"**:
   - UI disables start button and clears logs.
   - Spawns background daemon thread `worker()`.
   - Calls `run(video_path, target, model_size, save_original=True, log=...)`.
5. Worker runs `transcribe()`:
   - Faster-Whisper extracts audio stream using PyAV (`av`).
   - Runs Silero VAD filter (`vad_filter=True`) to prune silence.
   - Decodes audio in int8 precision on CPU with beam size 5.
   - Emits log progress every 10% elapsed media time.
   - Identifies source language (`info.language`).
6. If `save_original=True`, original segments written to `<video>.<source>.srt`.
7. Worker checks if `source == target`. If identical, processing completes.
8. Worker executes `translate_local()`:
   - Checks local Argos pack; if missing, triggers online download.
   - Translates segment texts one by one.
9. Translated segments written to `<video>.<target>.srt`.
10. GUI receives completion signal via `root.after()` and displays `messagebox.showinfo`.

### 3.2 Evaluation Against Functional Requirements

| Capability | Current Status | Technical Implementation | Gaps / Limitations |
| :--- | :--- | :--- | :--- |
| **Audio Transcription** | **Working** | `faster-whisper` (CTranslate2 + PyAV) | Hardcoded CPU int8; no GPU detection; no word-level timestamps; model reloaded every run. |
| **Language Detection** | **Working** | Whisper encoder language classification | No probability threshold check; short intro music can mislead detector; cannot force manual source language. |
| **Translation Engine** | **Working** | Argos Translate (OpenNMT / CTranslate2) | Line-by-line translation without context; fails on technical terms; online download on first use without offline fallback. |
| **Bilingual Subtitles** | **Missing** | None | User must manually inspect two separate SRT files in VLC; no stacked layout or dual styling. |
| **Terminology Preservation**| **Missing** | None | Technical terms are translated literally, often resulting in nonsensical Arabic expressions. |
| **Vocabulary Extraction** | **Missing** | None | No extraction of domain terms, keywords, definitions, or timestamped glossaries. |
| **Subtitle Editor** | **Missing** | None | No preview, playback, segment editing, timing adjustment, or correction UI. |
| **Multi-Format Export** | **Partial** | Basic `.srt` only | No VTT, ASS (advanced subtitles with styling), plain TXT, or printable PDF summary. |
| **Offline Independence** | **Partial** | Offline once cached | First run crashes if offline without clear diagnostic; model cache locations unmanaged (default user directories). |

---

## 4. Problems, Bottlenecks, and Engineering Risks

### 4.1 Architectural & Design Deficiencies
1. **Monolithic Anti-Pattern:** A single 281-line file mixes presentation logic, file I/O, AI model instantiation, translation networking, and progress tracking.
2. **Tight Coupling to Concrete Frameworks:** The processing pipeline is tightly bound to Tkinter callbacks (`root.after`). It cannot be tested headlessly or reused in a modern UI framework (such as PyQt/PySide or WebUI) without refactoring.
3. **Lack of Inversion of Control / Abstraction:** Transcription and translation engines are invoked directly. It is impossible to mock them for unit tests or swap them for alternate engines (e.g. Whisper.cpp, Batched Whisper, Ollama, local LLMs).

### 4.2 Concrete Bugs & Edge-Case Vulnerabilities
1. **Model Memory Leak & Initialization Overhead:**
   ```python
   def transcribe(video_path, model_size, log=print):
       model = WhisperModel(model_size, device="cpu", compute_type="int8")
   ```
   Every click on "Create subtitles" constructs a brand-new `WhisperModel`. For a `small` (460MB) or `medium` (1.5GB) model, loading from disk into RAM takes 5–20 seconds and can lead to memory bloat if multiple videos are processed sequentially without garbage collection.
2. **Destructive Line-by-Line Mutation:**
   ```python
   for i, seg in enumerate(segments, 1):
       seg["text"] = one(seg["text"])
   ```
   `segments` contains dicts originally returned from the transcriber. In-place mutation risks data inconsistency if another thread or callback accesses the segment list during execution.
3. **Fragile Target Parsing in GUI:**
   ```python
   target = target_var.get().strip()
   if "(" in target and target.endswith(")"):
       target = target[target.rindex("(") + 1 : -1]
   ```
   If a user types or pastes a custom ISO code or selects a formatted string that differs slightly, string slicing fails or yields invalid language codes.
4. **Unhandled Network Crash in Offline Environments:**
   In `install_pack()`:
   ```python
   argostranslate.package.update_package_index()
   ```
   If executed on an offline machine when the required language pack is not pre-installed, this call raises `urllib.error.URLError` or `requests.exceptions.ConnectionError`. The GUI catches it as a generic exception and shows an unhelpful raw error dialog without explaining that network access is needed for initial pack download.
5. **No File Overwrite Protection in Media Players:**
   `unique_path("video.en.srt")` produces `video.en.1.srt`. Standard media players (VLC, MPC-HC, MPV) do not associate `video.en.1.srt` with `video.mp4`, rendering the subtitle invisible to auto-discovery.

### 4.3 Performance & Resource Bottlenecks
1. **Sequential Single-Sentence Translation:**
   Translating 1,000 subtitle lines requires 1,000 individual CTranslate2 inference invocations in Python. In NMT models, batching sentences (e.g. batches of 32–64 segments) yields a **3x to 5x speedup**.
2. **CPU-Only Lock-in:**
   `device="cpu"` is hardcoded. Many Windows laptops have NVIDIA GeForce / RTX GPUs or Intel Iris Xe GPUs. Supporting CUDA when available drops transcription time for a 1-hour video from ~20 minutes to ~2 minutes.
3. **No Process Cancellation / Abort Mechanism:**
   The worker runs in a detached daemon thread. If a user selects a 3-hour video by mistake, there is no "Cancel" button. Closing the Tkinter window abruptly kills the process or leaves the thread running until app exit.

### 4.4 Translation & Terminology Pitfalls
1. **Loss of Technical Jargon:**
   General-purpose NMT models (like Argos Translate's OpenNMT models) are trained on general corpora (OPUS, news, Wikipedia). In software engineering, data science, and medicine:
   - "Prompt engineering" -> translated as "هندسة فورية" (instantaneous engineering).
   - "Overfitting" -> translated as "الإفراط في التركيب" or "تجاوز السعة".
   - "Pipeline" -> translated as "أنبوب النفط" (oil pipeline) or "خط أنابيب".
   - "Cache" -> translated as "مخبأ" (hiding place).
2. **BiDi (Bidirectional) Text Corruption:**
   Arabic is Right-to-Left (RTL), while English code and technical terms are Left-to-Right (LTR). When mixing English technical terms into an Arabic subtitle line without Unicode bidirectional isolation markers (`\u2066` LTR isolate, `\u2069` Pop isolate, or `\u200F` RLM), punctuation marks (`.`, `!`, `,`), brackets, and English words are swapped and mirrored across line boundaries in media players.

### 4.5 Dependency & Installation Risks
1. **Strict Python 3.10 Gatekeeping:**
   `setup.bat` immediately exits on Python 3.11, 3.12, 3.13, and 3.14. Users with pre-existing Python installations on Windows cannot use the tool without installing a secondary legacy Python runtime.
2. **Unpinned Deep C-Extensions:**
   `torch==2.1.0` and `ctranslate2==4.9.1` require matching Windows VC++ runtimes. Without bundling or statically linking the required DLLs, standard Windows machines often fail with `DLL load failed while importing _C`.
3. **Lack of Automated Tests:**
   The project has **zero unit tests, integration tests, or regression suites**. Any modification to `fmt_ts`, `transcribe`, or `translate_local` cannot be verified automatically.

---

## 5. Target Architecture: Modular Study Companion

To evolve this tool into a professional desktop application, the architecture must transition from a single script to a clean, layered, decoupled design adhering to **Clean Architecture** and **SOLID** principles.

```
┌────────────────────────────────────────────────────────────────────────┐
│                        Presentation Layer (UI)                         │
│   Tkinter / CustomTkinter / PyQt ──► ViewModels & State Controllers    │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │ Events & Commands
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│                       Application Services Layer                       │
│                   Pipeline Orchestrator & Coordinator                  │
│        (Task Queue, Job Cancellation, Progress Event Aggregator)        │
└───────────┬───────────────────────┼──────────────────────────┬─────────┘
            │                       │                          │
            ▼                       ▼                          ▼
┌───────────────────────┐ ┌───────────────────┐ ┌────────────────────────┐
│  Transcription Engine │ │Translation Engine │ │ Terminology & Vocab    │
│  - Faster-Whisper ASR │ │ - Argos Translate │ │ - Keyword Extractor    │
│  - CUDA / CPU Manager │ │ - Batched NMT     │ │ - Technical Glossary   │
│  - Word-level Timings │ │ - BiDi Formatter  │ │ - Contextual Meaning   │
└───────────────────────┘ └───────────────────┘ └────────────────────────┘
            │                       │                          │
            └───────────────────────┼──────────────────────────┘
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│                        Domain & Export Services                        │
│   Subtitle Formatter (SRT, VTT, ASS Bilingual)  ──► PDF Study Exporter │
└───────────────────────────────────┬────────────────────────────────────┘
                                    │
                                    ▼
┌────────────────────────────────────────────────────────────────────────┐
│                       Infrastructure & Storage                         │
│   Config Store  │  Logging & Diagnostics  │  Offline Model Cache Mgmt  │
└────────────────────────────────────────────────────────────────────────┘
```

### 5.1 Component Responsibilities

#### 1. Presentation Layer (`app/ui/`)
- Pure UI view components. Zero direct knowledge of Whisper or Argos.
- Communicates exclusively with ViewModels/Controllers via an asynchronous observer or signals pattern.
- Thread-safe UI updates for progress percentages, live wave/timeline display, and log consoles.

#### 2. Pipeline Coordinator (`app/core/pipeline.py`)
- Coordinates the execution steps: Audio Extraction -> ASR Transcription -> Terminology Detection -> Translation -> Subtitle Synthesis -> File Export.
- Implements `CancellationToken` support to cleanly interrupt background tasks.
- Publishes fine-grained progress events (`JobProgress(stage="ASR", percent=45.0, eta_seconds=120)`).

#### 3. Transcription Service (`app/services/transcription/`)
- Abstract base class `BaseTranscriptionEngine`.
- Concrete implementation: `FasterWhisperEngine`.
- **Hardware-Aware Initialization:** Automatically inspects system for CUDA-capable GPUs and cuDNN libraries; gracefully falls back to optimized multi-threaded CPU int8 inference.
- **Model Lifecycle Manager:** Persistent model caching across runs; does not re-read multi-gigabyte models from disk unnecessarily.
- **Word-Level Timing Support:** Captures exact word boundaries for precise bilingual synchronization.

#### 4. Translation Service (`app/services/translation/`)
- Abstract base class `BaseTranslationEngine`.
- Concrete implementation: `ArgosTranslationEngine` with batched sentence inference.
- Offline model verification: checks local repository before network attempts; provides clear guidance if an offline pack is missing.
- **Arabic Text Sanitization & BiDi Processor:** Injects proper directional marks (`\u200F` / Unicode isolation) so mixed Arabic-English technical lines render accurately in media players.

#### 5. Terminology & Vocabulary Extraction (`app/services/vocabulary/`)
- **Technical Glossary Engine:** Scans transcripts against curated domain glossaries (Software Engineering, Machine Learning, Cloud, Hardware, General Science).
- **Placeholder Masking:** Protects technical terms during machine translation (e.g. replacing `Kubernetes cluster` with a token `__TECH_TERM_0__`, then restoring it post-translation to avoid garbled translation).
- **Vocabulary Extraction Service:** Identifies low-frequency domain terms, links them to timestamps in the video, and prepares a study vocabulary list.

#### 6. Subtitle & Multi-Format Exporter (`app/services/export/`)
- **Subtitle Generation:**
  - `SrtWriter`: Standard subrip format with CPL wrapping (max 37 chars/line).
  - `VttWriter`: WebVTT format for browser players.
  - `AssWriter`: Advanced SubStation Alpha format enabling **custom bilingual styling** (e.g. English original in smaller yellow font, Arabic translation in prominent white font below, perfectly synchronized).
  - `TextWriter`: Clean plain-text transcription for reading notes.
  - `PdfStudyExporter`: Formatted printable PDF study guide containing summary, bilingual script, and key technical vocabulary table with timestamps.

#### 7. Configuration & Logging (`app/core/config.py`, `app/core/logger.py`)
- Centralized user settings (stored in `%APPDATA%\SubtitleMaker\config.json`).
- Rotating file logger (`app.log`) capturing detailed diagnostic traces even when launched via `pythonw.exe`.

---

## 6. Phased Development Roadmap (Phases 1 to 9)

```
[Phase 1: Architecture & Refactoring]
         │
         ▼
[Phase 2: Improved Transcription] ──► [Phase 4: Terminology Preservation]
         │                                       │
         ▼                                       ▼
[Phase 3: Bilingual Subtitles]    ──► [Phase 5: Vocabulary Extraction]
                                                 │
                                                 ▼
[Phase 7: Modern Desktop UI]      ◄── [Phase 6: Subtitle & Vocab Editor]
         │
         ▼
[Phase 8: Testing & Optimization] ──► [Phase 9: Packaging & Distribution]
```

---

### Phase 1: Architecture and Modular Refactoring
- **Objective:** Deconstruct `subtitle_tool.py` into a clean, decoupled package without changing runtime behavior or breaking existing features.
- **Files Affected:**
  - Create package directory `subtitle_maker/`
  - `subtitle_maker/core/{config, pipeline, events, exceptions}.py`
  - `subtitle_maker/services/{transcription, translation, export}.py`
  - `subtitle_maker/ui/{gui, cli}.py`
  - Retain `subtitle_tool.py` as a backward-compatible shim.
- **Technical Requirements:**
  - Decouple GUI from processing using an event-driven `ProgressObserver`.
  - Introduce thread-safe cancellation tokens.
  - Implement structured rotating file logging (`app.log`).
- **Dependencies:** Standard library (`logging`, `threading`, `queue`, `dataclasses`, `pathlib`).
- **Acceptance Criteria:**
  - CLI and GUI run identically to legacy script.
  - `subtitle_tool.py` acts as a facade importing from the new architecture.
  - All errors written to `app.log`.
- **Potential Risks:** Regressions in Tkinter event scheduling if thread callbacks are improperly marshaled.

---

### Phase 2: Improved Transcription Engine
- **Objective:** Maximize transcription speed, accuracy, and resource efficiency.
- **Files Affected:**
  - `subtitle_maker/services/transcription/faster_whisper_engine.py`
  - `subtitle_maker/services/transcription/hardware.py`
  - `subtitle_maker/core/models_manager.py`
- **Technical Requirements:**
  - Auto-detect CUDA GPU availability; default to GPU if functional, fall back to CPU int8.
  - Singleton model lifecycle manager to prevent reloading models between runs.
  - Enable word-level timestamps (`word_timestamps=True`) for downstream precision editing.
  - Configurable VAD threshold parameters and repetition penalties to eliminate hallucination loops.
- **Dependencies:** `faster-whisper`, `ctranslate2`, optional `torch` CUDA runtime.
- **Acceptance Criteria:**
  - System automatically uses GPU when available.
  - Subsequent transcription runs reuse cached in-memory model.
  - Returns segment data enriched with word boundaries.
- **Potential Risks:** Incompatible CUDA/cuDNN DLLs on Windows machines; must implement graceful runtime fallback to CPU.

---

### Phase 3: Bilingual Subtitle Generation & BiDi Formatting
- **Objective:** Generate synchronized stacked bilingual subtitles (English + Arabic) with correct text directionality.
- **Files Affected:**
  - `subtitle_maker/services/export/srt_writer.py`
  - `subtitle_maker/services/export/ass_writer.py`
  - `subtitle_maker/services/translation/bidi_sanitizer.py`
- **Technical Requirements:**
  - Stacked layout: Line 1 = Original English (or source), Line 2 = Arabic translation.
  - Generate `.ass` (Advanced SubStation Alpha) with custom styles: primary Arabic font (e.g. Arial or Tahoma, size 24, white) and secondary English font (size 18, yellow, semi-transparent).
  - Apply Unicode BiDi control characters (`\u200F` and LTR isolation) to prevent English technical words from scrambling Arabic sentence punctuation.
- **Dependencies:** Python standard library; optional `python-bidi` / `arabic-reshaper` if rendering ASS bitmaps directly.
- **Acceptance Criteria:**
  - User can toggle "Bilingual Subtitle" output.
  - Output file `<video>.bilingual.srt` and `<video>.bilingual.ass` generated.
  - Mixed Arabic/English sentences display correctly without reversed punctuation in VLC and MPV.
- **Potential Risks:** Inconsistent font rendering across third-party media players on older Windows builds.

---

### Phase 4: Technical Terminology Preservation
- **Objective:** Prevent machine translation from corrupting computer science, programming, and technical terminology.
- **Files Affected:**
  - `subtitle_maker/services/terminology/glossary_manager.py`
  - `subtitle_maker/services/terminology/masking.py`
  - `resources/glossaries/cs_en_ar.json`
- **Technical Requirements:**
  - Pre-translation NER (Named Entity Recognition) and keyword matching against an offline JSON domain glossary (e.g. "REST API", "pointer", "thread", "middleware", "transformer").
  - Token masking: substitute technical keywords with unique XML/ASCII markers (`___TERM_42___`) prior to Argos translation.
  - Post-translation unmasking: replace markers with either:
    - The original English term (e.g. "الـ API الخاص بالخدمة").
    - The standard accepted Arabic technical term alongside English in parentheses.
- **Dependencies:** Standard library regex and JSON; optional lightweight fuzzy matcher.
- **Acceptance Criteria:**
  - Technical terms in benchmark transcripts remain uncorrupted post-translation.
  - User can add custom terms to a local glossary file.
- **Potential Risks:** Argos Translate altering or dropping non-standard token markers; requires robust regex pattern design.

---

### Phase 5: Technical Vocabulary Extraction & Study Companion
- **Objective:** Extract domain vocabulary with timestamps and generate a comprehensive study sheet for the video.
- **Files Affected:**
  - `subtitle_maker/services/vocabulary/extractor.py`
  - `subtitle_maker/services/vocabulary/summarizer.py`
  - `subtitle_maker/services/export/pdf_exporter.py`
- **Technical Requirements:**
  - Extract key terms by comparing video transcript against general English word frequencies (identifying domain-specific keywords).
  - Record the first occurrence timestamp for each technical term.
  - Generate a formatted markdown summary and exportable printable PDF study sheet containing:
    - Video title & metadata
    - High-frequency technical glossary with timestamps (clickable links where supported)
    - Full dual-language transcript
- **Dependencies:** `reportlab` or `weasyprint` (or pure HTML-to-PDF via headless browser/script) for PDF generation.
- **Acceptance Criteria:**
  - Generates `<video>_study_guide.pdf` containing vocabulary glossary and timestamps.
  - Terms matched with their Arabic translations/definitions.
- **Potential Risks:** PDF rendering libraries adding significant installation footprint; must select lightweight dependency (e.g. `reportlab`).

---

### Phase 6: Subtitle & Vocabulary Editor
- **Objective:** Allow users to review, edit, and fine-tune subtitles and extracted vocabulary before final export.
- **Files Affected:**
  - `subtitle_maker/ui/editor/subtitle_grid.py`
  - `subtitle_maker/ui/editor/timeline_view.py`
  - `subtitle_maker/ui/editor/vocab_panel.py`
- **Technical Requirements:**
  - Two-column synchronized editor table: Left = Original language, Right = Arabic translation.
  - Interactive playback synchronization: clicking a subtitle jumps media preview to timestamp.
  - In-place editing of text, start times, and end times.
  - Vocabulary approval panel: users can check/uncheck terms to include in the study sheet.
- **Dependencies:** GUI framework components.
- **Acceptance Criteria:**
  - User can alter text and save updated SRT/VTT/ASS/PDF.
  - Split and merge operations for subtitle segments.
- **Potential Risks:** Complexity of media player embedding on Windows without heavy dependencies; can integrate lightweight VLC ActiveX or Tkinter video frame.

---

### Phase 7: Modern Desktop UI
- **Objective:** Replace legacy Tkinter widgets with a responsive, modern Windows interface featuring dark/light modes and accessibility.
- **Files Affected:**
  - `subtitle_maker/ui/modern/`
  - `subtitle_maker/ui/components/{dropzone, progress_cards, language_selector}.py`
- **Technical Requirements:**
  - Drag-and-drop video file selection.
  - Live progress visualization: percentage, ETA timer, and current pipeline stage indicator.
  - Arabic RTL UI localization support.
  - Non-blocking asynchronous interface using modern desktop styling (`CustomTkinter` or `PyQt6`).
- **Dependencies:** `customtkinter` (lightweight, zero-C-dependency modern wrapper over Tkinter) or `PySide6`.
- **Acceptance Criteria:**
  - Polished modern UI matching Windows 11 Fluent aesthetic.
  - Supports full drag-and-drop file ingestion.
- **Potential Risks:** Introducing large GUI framework bloat; `customtkinter` recommended as it retains Tkinter's lightweight profile without heavy Qt binaries.

---

### Phase 8: Testing, Benchmarking & Optimization
- **Objective:** Establish end-to-end test coverage, performance benchmarks, and memory profiling.
- **Files Affected:**
  - `tests/test_transcription.py`
  - `tests/test_translation.py`
  - `tests/test_bidi.py`
  - `tests/test_export.py`
  - `benchmarks/run_benchmarks.py`
- **Technical Requirements:**
  - Unit tests covering timestamp formatting, SRT parsing, masking, and export formatting.
  - Integration tests with dummy 5-second audio fixtures.
  - Memory profiling to verify zero resource leakage across sequential jobs.
- **Dependencies:** `pytest`, `pytest-cov`, `psutil`.
- **Acceptance Criteria:**
  - Test suite passes with >85% coverage on core services.
  - Memory footprint remains stable after 10 consecutive transcription runs.
- **Potential Risks:** Long CI test runtimes if testing with full Whisper models; must use `tiny` or mocked engine fixtures.

---

### Phase 9: Windows Packaging & Standalone Distribution
- **Objective:** Provide a single-click installer or standalone portable directory requiring zero pre-installed Python runtime.
- **Files Affected:**
  - `packaging/pyinstaller.spec`
  - `packaging/build_portable.bat`
  - `installer/setup_inno.iss`
- **Technical Requirements:**
  - Standalone bundled distribution using PyInstaller with embedded Python runtime.
  - Pre-package common language models (`tiny`, `base`, and English-Arabic Argos packs) into an optional "Full Offline" offline installer.
  - Inno Setup installer creating desktop shortcuts and registering file associations for media files.
- **Dependencies:** `pyinstaller`, Inno Setup (Windows).
- **Acceptance Criteria:**
  - Application installs and executes on a clean Windows machine without Python installed.
  - Launches with zero console flicker and functional offline translation out of the box.
- **Potential Risks:** Large installer size (1–2 GB) when bundling speech models; mitigate by offering "Lightweight" (downloads models on first use) and "Offline Bundle" editions.

---

## 7. Technology Stack & Dependency Evaluation

| Component | Current Technology | Proposed Target | Architectural Rationale |
| :--- | :--- | :--- | :--- |
| **ASR Engine** | Faster-Whisper (CPU int8) | Faster-Whisper (CUDA + CPU auto-select) | Retains high-speed CTranslate2 engine while unlocking 10x GPU acceleration where present. |
| **Translation Engine** | Argos Translate (single line) | Argos Translate (batched) + Local LLM option | Argos remains primary offline engine; batching accelerates throughput; terminology masking fixes accuracy. |
| **GUI Framework** | Standard Tkinter | CustomTkinter | Delivers modern dark/light Windows 11 UI without the 150MB+ runtime overhead of Qt. |
| **Bilingual Formatter** | None | Custom ASS & SRT BiDi Engine | Native Python solution enforcing correct Arabic RTL rendering without native C library dependencies. |
| **Study PDF Exporter** | None | ReportLab | Lightweight, mature, pure-Python PDF generation with zero external dependencies. |
| **Python Compatibility**| Pinned Python 3.10 only | Python 3.10, 3.11, 3.12 support | Removes restrictive setup barrier while maintaining wheel compatibility. |
| **Distribution** | Batch scripts + raw venv | PyInstaller + Inno Setup | Eliminates manual Python installation requirement for end users. |

---

## 8. Audit Synthesis & Immediate Next Steps

### 8.1 Summary of Findings

```
┌─────────────────────────────────────────────────────────────────────────┐
│                           CURRENT STATUS                                │
├──────────────────────────┬──────────────────────────────────────────────┤
│ What Currently Works     │ • Faster-Whisper speech decoding on CPU      │
│                          │ • Automatic source language detection        │
│                          │ • Argos Translate integration                │
│                          │ • Basic sequential SRT file writing          │
│                          │ • Functional Tkinter GUI with thread safety  │
├──────────────────────────┼──────────────────────────────────────────────┤
│ What Needs Fixing        │ • Hardcoded CPU restriction (ignores GPU)    │
│                          │ • In-memory model reloading on every run     │
│                          │ • Line-by-line slow translation calls        │
│                          │ • Corrupted technical terms in Arabic        │
│                          │ • Arabic/English punctuation flip (BiDi bug) │
│                          │ • Silent crashes under pythonw.exe           │
│                          │ • Restrictive Python 3.10 installer gate     │
│                          │ • Missing progress bar & cancellation button │
├──────────────────────────┼──────────────────────────────────────────────┤
│ What Must Be Preserved   │ • 100% local, offline privacy architecture   │
│                          │ • Faster-Whisper & Argos core pipeline       │
│                          │ • Concurrent generation of original SRT      │
│                          │ • Simple, accessible desktop workflow        │
└──────────────────────────┴──────────────────────────────────────────────┘
```

### 8.2 Recommended Architecture
A layered **Clean Architecture** with strict separation between Presentation, Application Pipeline, Domain Engines (ASR, Translation, Terminology, Vocabulary), and Exporters. All state mutations managed via thread-safe observers with full cancellation and logging support.

### 8.3 Recommended Next Implementation Step
**Phase 1: Architecture and Modular Refactoring**
Refactor `subtitle_tool.py` into a structured, modular package (`subtitle_maker/`) with dedicated services for transcription, translation, and export, backed by unified logging and cancellation support, while preserving 100% functional parity with the existing tool.

---
*Report completed. Implementation paused awaiting user review and Phase 1 approval.*
