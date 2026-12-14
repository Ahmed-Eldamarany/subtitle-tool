"""
High-performance, distilled OPUS-MT English-to-Arabic translation service using CTranslate2 and SentencePiece.

Model: ahmadsy/en-ar-distil-opus-mt (CTranslate2 INT8 format)
License: Creative Commons Attribution 4.0 International (CC-BY-4.0)
Base Model: Helsinki-NLP/opus-mt-en-ar (OPUS-100 dataset)

Features:
- Thread-safe lazy loading and caching (loaded exactly once).
- Pure CPU INT8 execution optimized for low memory (~85 MB footprint) and fast inference.
- SentencePiece subword tokenization with zero extra heavy dependencies.
- Integrated TechnicalGlossary for domain-specific Arabic refinement.
- Graceful cancellation support and progress reporting.
- In-place segment mutation preserving timestamps and list identity.
"""
import os
from pathlib import Path
import threading
from typing import Any, Callable, Dict, List, Optional

from app.core.logger import get_logger
from app.services.translation.glossary import TechnicalGlossary

logger = get_logger("translation.opus")


class OpusTranslationService:
    """Manages the ahmadsy/en-ar-distil-opus-mt CTranslate2 model lifecycle and translation."""

    MODEL_REPO_ID = "ahmadsy/en-ar-distil-opus-mt"
    _translator: Optional[Any] = None
    _sp_src: Optional[Any] = None
    _sp_tgt: Optional[Any] = None
    _model_dir: Optional[str] = None
    _lock: threading.Lock = threading.Lock()

    @classmethod
    def get_model_path(cls, log: Callable[[str], None] = print) -> str:
        """
        Locates the local CTranslate2 INT8 model directory.
        Checks existing HuggingFace hub cache first for offline operation.
        Downloads the lightweight INT8 directory if not already present.
        """
        if cls._model_dir and os.path.exists(cls._model_dir):
            return cls._model_dir

        hub_cache = Path.home() / ".cache" / "huggingface" / "hub" / f"models--{cls.MODEL_REPO_ID.replace('/', '--')}"
        snapshots_dir = hub_cache / "snapshots"

        if snapshots_dir.exists():
            for snap in snapshots_dir.glob("*"):
                ct2_candidate = snap / "ct2-int8"
                if (ct2_candidate / "model.bin").exists() and (ct2_candidate / "source.spm").exists():
                    cls._model_dir = str(ct2_candidate)
                    logger.info("Found cached OPUS-MT model at: %s", cls._model_dir)
                    return cls._model_dir

        # Not found in cache; download via huggingface_hub
        log("Downloading English-to-Arabic neural translation model (one-time, ~85 MB)...")
        logger.info("Downloading OPUS-MT model from Hugging Face: %s", cls.MODEL_REPO_ID)
        from huggingface_hub import snapshot_download

        downloaded_root = snapshot_download(
            repo_id=cls.MODEL_REPO_ID,
            allow_patterns=["ct2-int8/*", "source.spm", "target.spm", "vocab.json", "README.md", "ATTRIBUTION.md"],
        )
        ct2_dir = os.path.join(downloaded_root, "ct2-int8")
        if not os.path.exists(os.path.join(ct2_dir, "model.bin")):
            raise FileNotFoundError(f"Model file model.bin not found in {ct2_dir}")

        cls._model_dir = ct2_dir
        log("Neural translation model downloaded successfully.")
        logger.info("OPUS-MT model ready at: %s", cls._model_dir)
        return cls._model_dir

    @classmethod
    def load_model(cls, log: Callable[[str], None] = print) -> None:
        """Thread-safe lazy initialization of CTranslate2 Translator and SentencePiece processors."""
        if cls._translator is not None and cls._sp_src is not None and cls._sp_tgt is not None:
            return

        with cls._lock:
            if cls._translator is not None and cls._sp_src is not None and cls._sp_tgt is not None:
                return

            import ctranslate2
            import sentencepiece as spm

            ct2_dir = cls.get_model_path(log)
            log("Loading English-to-Arabic neural translation engine into memory...")
            logger.info("Initializing CTranslate2 Translator from %s (CPU, int8, 2 threads)", ct2_dir)

            sp_src_file = os.path.join(ct2_dir, "source.spm")
            sp_tgt_file = os.path.join(ct2_dir, "target.spm")

            sp_src = spm.SentencePieceProcessor()
            sp_src.load(sp_src_file)

            sp_tgt = spm.SentencePieceProcessor()
            sp_tgt.load(sp_tgt_file)

            translator = ctranslate2.Translator(
                ct2_dir,
                device="cpu",
                compute_type="int8",
                intra_threads=2,
                inter_threads=1,
            )

            cls._sp_src = sp_src
            cls._sp_tgt = sp_tgt
            cls._translator = translator
            logger.info("OPUS-MT translation engine successfully initialized.")

    @classmethod
    def translate_single(
        cls,
        text: str,
        prev_en: Optional[str] = None,
        next_en: Optional[str] = None,
    ) -> str:
        """
        Translates a single English sentence to high-quality Arabic.
        Applies SentencePiece tokenization, CTranslate2 inference, and TechnicalGlossary refinement.
        """
        if not text or not text.strip():
            return ""

        cls.load_model()
        assert cls._sp_src is not None
        assert cls._sp_tgt is not None
        assert cls._translator is not None

        # Prepare tokens with EOS marker
        tokens = cls._sp_src.encode(text.strip(), out_type=str) + ["</s>"]

        # Run INT8 inference with beam_size=2 and repetition penalty to prevent token looping
        results = cls._translator.translate_batch(
            [tokens],
            beam_size=2,
            repetition_penalty=1.2,
            max_decoding_length=200,
        )
        raw_ar = cls._sp_tgt.decode(results[0].hypotheses[0])

        # Apply technical glossary and domain refinement
        refined_ar = TechnicalGlossary.refine_arabic_translation(
            text, raw_ar, prev_en=prev_en, next_en=next_en
        )
        return refined_ar

    @classmethod
    def translate(
        cls,
        segments: List[Dict[str, Any]],
        log: Callable[[str], None] = print,
        cancel_check: Optional[Callable[[], bool]] = None,
    ) -> List[Dict[str, Any]]:
        """
        Translates a list of subtitle segments from English to Arabic.
        Preserves segment object identity, timestamps, and order.

        The translated text is built on detached copies and spliced back into ``segments``
        only after the entire batch succeeds. A failed or cancelled batch therefore leaves
        the input list fully untranslated for a fallback engine to retry safely.
        """
        total = len(segments)
        logger.info("Starting OPUS-MT translation for %d segments", total)
        cls.load_model(log)

        # Translate into detached copies so the caller's segments stay untouched until the
        # whole batch succeeds. If any segment raises (including InterruptedError), nothing is
        # written back and a fallback engine receives the original English text, not a
        # half-translated Arabic list.
        source_texts = [seg.get("text", "") for seg in segments]
        translated = [dict(seg) for seg in segments]

        for i, seg in enumerate(translated):
            if cancel_check and cancel_check():
                logger.info("Translation cancelled by user at segment %d/%d", i + 1, total)
                raise InterruptedError("Translation was cancelled.")

            prev_en = source_texts[i - 1] if i > 0 else None
            next_en = source_texts[i + 1] if i + 1 < total else None
            seg["text"] = cls.translate_single(source_texts[i], prev_en=prev_en, next_en=next_en)

            line_num = i + 1
            if line_num % 25 == 0 or line_num == total:
                log(f"  translation {line_num}/{total} lines")

        # Commit atomically: only a fully translated batch replaces the caller's text.
        segments[:] = translated

        logger.info("OPUS-MT translation successfully completed for %d segments.", total)
        return segments
