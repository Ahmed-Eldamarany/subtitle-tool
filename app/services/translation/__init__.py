"""
Translation services.
"""
from app.services.translation.argos_service import ArgosService, translate
from app.services.translation.glossary import TechnicalGlossary
from app.services.translation.opus_service import OpusTranslationService

__all__ = ["ArgosService", "OpusTranslationService", "TechnicalGlossary", "translate"]
