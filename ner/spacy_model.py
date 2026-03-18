"""
spaCy NER detector — fast baseline for common entity types.
Uses en_core_web_sm by default.
"""

from __future__ import annotations

import logging
from typing import List

import spacy

from config.settings import settings
from utils.span_utils import Entity

logger = logging.getLogger(__name__)

# ── spaCy label → canonical PII label ────────────────────────
_LABEL_MAP = {
    "PERSON": "NAME",
    "ORG": "ORG",
    "GPE": "LOCATION",
    "LOC": "LOCATION",
    "FAC": "LOCATION",
    "DATE": "DATE",
    "TIME": "TIME",
    "MONEY": "AMOUNT",
    "CARDINAL": None,       # usually not PII
    "ORDINAL": None,
    "QUANTITY": None,
    "PERCENT": None,
    "NORP": None,
    "EVENT": None,
    "WORK_OF_ART": None,
    "LAW": None,
    "LANGUAGE": None,
    "PRODUCT": None,
}


class SpacyDetector:
    """Wraps spaCy NER for PII-relevant entities."""

    def __init__(self, model_name: str | None = None):
        model_name = model_name or settings.SPACY_MODEL
        logger.info("Loading spaCy model: %s …", model_name)
        self._nlp = spacy.load(model_name)
        logger.info("spaCy model loaded.")

    def detect(self, text: str) -> List[Entity]:
        """Return PII-relevant entities found by spaCy."""
        if not text.strip():
            return []

        doc = self._nlp(text)
        entities: List[Entity] = []

        for ent in doc.ents:
            canonical = _LABEL_MAP.get(ent.label_)
            if canonical is None:
                continue  # skip non-PII labels

            entities.append(
                Entity(
                    start=ent.start_char,
                    end=ent.end_char,
                    label=canonical,
                    value=ent.text,
                    source="spacy",
                    score=0.85,  # spaCy doesn't expose per-entity confidence
                )
            )

        return entities
