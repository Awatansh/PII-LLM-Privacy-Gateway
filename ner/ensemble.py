"""
NER Ensemble — merges detections from Transformer, spaCy, and Regex detectors.

Final prediction = union of all detections with overlaps resolved.
"""

from __future__ import annotations

import logging
from typing import List

from utils.span_utils import Entity, resolve_conflicts

from ner.transformer import TransformerDetector
from ner.spacy_model import SpacyDetector
from ner.regex_rules import RegexDetector

logger = logging.getLogger(__name__)


class EnsembleDetector:
    """
    Runs all three NER backends and merges results:
      1. DeBERTa Transformer (contextual, high recall)
      2. spaCy (fast, general)
      3. Regex (deterministic, structured patterns)
    """

    def __init__(self):
        logger.info("Initializing NER Ensemble …")
        self._transformer = TransformerDetector()
        self._spacy = SpacyDetector()
        self._regex = RegexDetector()
        logger.info("NER Ensemble ready.")

    def detect(self, text: str) -> List[Entity]:
        """
        Run all detectors, merge, resolve overlaps, and return a de-duplicated
        entity list sorted by start offset.
        """
        # 1. Gather predictions from each detector
        transformer_ents = self._transformer.detect(text)
        spacy_ents = self._spacy.detect(text)
        regex_ents = self._regex.detect(text)

        logger.debug(
            "Detections → transformer=%d  spacy=%d  regex=%d",
            len(transformer_ents), len(spacy_ents), len(regex_ents),
        )

        # 2. Union
        all_ents = transformer_ents + spacy_ents + regex_ents

        # 3. Resolve overlapping spans (keep longest)
        merged = resolve_conflicts(all_ents)

        # 4. Sort by start offset (ascending) for downstream consumers
        merged.sort(key=lambda e: e.start)

        logger.info("Ensemble merged: %d final entities from %d raw", len(merged), len(all_ents))
        return merged
