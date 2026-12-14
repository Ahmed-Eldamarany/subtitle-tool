"""
Translation service wrapping Argos Translate.
Preserves exact offline package management, direct and pivot translation routes.
"""
from typing import Any, Callable, Dict, List, Optional

from app.core.logger import get_logger

logger = get_logger("translation")


def install_pack(source: str, target: str, log: Callable[[str], None] = print) -> bool:
    """Verifies or installs an Argos Translate language package."""
    import argostranslate.package
    import argostranslate.translate

    logger.info("Checking translation pack availability for %s -> %s", source, target)
    installed = argostranslate.translate.get_installed_languages()
    have = any(
        any(tt.to_lang.code == target for tt in lang.translations_from)
        for lang in installed
        if lang.code == source
    )
    if have:
        logger.info("Translation pack %s -> %s is already installed.", source, target)
        return True

    log(f"Checking offline translation pack {source} -> {target}...")
    logger.info("Updating package index for %s -> %s", source, target)
    argostranslate.package.update_package_index()
    pkgs = argostranslate.package.get_available_packages()
    match = next(
        (p for p in pkgs if p.from_code == source and p.to_code == target), None
    )
    if match is None:
        logger.warning("No translation package found matching %s -> %s", source, target)
        return False

    log(f"Downloading offline translation pack {source} -> {target} (one time)...")
    logger.info("Downloading and installing package for %s -> %s", source, target)
    download_path = match.download()
    argostranslate.package.install_from_path(download_path)
    log("Translation pack installed.")
    logger.info("Successfully installed translation pack %s -> %s", source, target)
    return True


def translate_local(
    segments: List[Dict[str, Any]],
    source: str,
    target: str,
    log: Callable[[str], None] = print,
    cancel_check: Optional[Callable[[], bool]] = None,
) -> List[Dict[str, Any]]:
    """
    Translates a list of subtitle segments from source language to target language.
    Preserves pivot translation through English when direct packs are unavailable.
    """
    import argostranslate.translate

    logger.info("Starting translation of %d segments from '%s' to '%s'", len(segments), source, target)

    direct = install_pack(source, target, log)
    if not direct:
        if source == "en" or target == "en":
            error_msg = f"No offline translation pack for {source} -> {target}."
            logger.error(error_msg)
            raise RuntimeError(error_msg)

        log(f"No direct {source} -> {target} pack; translating through English.")
        logger.info("No direct pack; pivoting through English: %s -> en -> %s", source, target)
        if not install_pack(source, "en", log) or not install_pack("en", target, log):
            error_msg = f"No offline translation route for {source} -> {target}."
            logger.error(error_msg)
            raise RuntimeError(error_msg)

    # Pre-resolve translation model(s) once to avoid repeated language registry lookups
    if direct:
        tr_direct = argostranslate.translate.get_translation_from_codes(source, target)
        if tr_direct is None:
            error_msg = f"Failed to obtain translation model for {source} -> {target}."
            logger.error(error_msg)
            raise RuntimeError(error_msg)

        def one(text: str) -> str:
            if not text or not text.strip():
                return ""
            return tr_direct.translate(text)
    else:
        tr_to_en = argostranslate.translate.get_translation_from_codes(source, "en")
        tr_from_en = argostranslate.translate.get_translation_from_codes("en", target)
        if tr_to_en is None or tr_from_en is None:
            error_msg = f"Failed to obtain pivot translation models for {source} -> {target}."
            logger.error(error_msg)
            raise RuntimeError(error_msg)

        def one(text: str) -> str:
            if not text or not text.strip():
                return ""
            intermediate = tr_to_en.translate(text)
            if not intermediate or not intermediate.strip():
                return ""
            return tr_from_en.translate(intermediate)

    total = len(segments)
    for i, seg in enumerate(segments, 1):
        if cancel_check and cancel_check():
            logger.info("Translation cancelled by user at segment %d/%d", i, total)
            raise InterruptedError("Translation was cancelled.")

        seg["text"] = one(seg["text"])

        if i % 50 == 0:
            log(f"  translation {i}/{total} lines")

    logger.info("Translation completed for %d segments.", len(segments))
    return segments


class ArgosService:
    """Service wrapping translation operations (OPUS-MT for en->ar with technical glossary, Argos for others/fallback)."""

    @staticmethod
    def ensure_pack(source: str, target: str, log: Callable[[str], None] = print) -> bool:
        return install_pack(source, target, log=log)

    @staticmethod
    def translate(
        segments: List[Dict[str, Any]],
        source: str,
        target: str,
        log: Callable[[str], None] = print,
        cancel_check: Optional[Callable[[], bool]] = None,
        engine: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        # Use primary neural OPUS-MT engine for English-to-Arabic with technical glossary
        if source.lower() == "en" and target.lower() == "ar" and (engine or "opus").lower() != "argos":
            try:
                from app.services.translation.opus_service import OpusTranslationService
                logger.info("Routing English-to-Arabic translation to primary OPUS-MT engine")
                return OpusTranslationService.translate(segments, log=log, cancel_check=cancel_check)
            except Exception as e:
                if isinstance(e, InterruptedError):
                    raise
                logger.warning("Primary OPUS-MT engine failed (%s); falling back to Argos Translate", e)
                log("Primary neural translation failed; falling back to Argos...")

        return translate_local(segments, source, target, log=log, cancel_check=cancel_check)


def translate(
    segments: List[Dict[str, Any]],
    src_lang: str = "en",
    target_lang: str = "ar",
    log: Callable[[str], None] = print,
    cancel_check: Optional[Callable[[], bool]] = None,
    engine: Optional[str] = None,
) -> List[Dict[str, Any]]:
    """
    Functional translation router used by the UI.

    English-to-Arabic is served by the primary OPUS-MT engine (with the technical
    glossary); every other language pair, and any OPUS fallback, goes through Argos
    Translate. Accepts ``src_lang``/``target_lang`` for the UI's calling convention.
    """
    return ArgosService.translate(
        segments,
        source=src_lang,
        target=target_lang,
        log=log,
        cancel_check=cancel_check,
        engine=engine,
    )
