"""
Span / entity utilities used across NER detectors and the masking engine.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import List


@dataclass
class Entity:
    """A single detected PII span."""
    start: int          # character offset (inclusive)
    end: int            # character offset (exclusive)
    label: str          # canonical label, e.g. NAME, EMAIL
    value: str          # the original text
    source: str = ""    # which detector found it (transformer / spacy / regex)
    score: float = 1.0  # confidence score


def resolve_conflicts(entities: List[Entity]) -> List[Entity]:
    """
    Remove overlapping spans — keep the *longest* span when two overlap.
    If lengths are equal, prefer higher confidence score.
    """
    if not entities:
        return []

    # Sort by start, then by length descending (longest first)
    sorted_ents = sorted(entities, key=lambda e: (e.start, -(e.end - e.start)))

    merged: List[Entity] = [sorted_ents[0]]
    for ent in sorted_ents[1:]:
        last = merged[-1]
        if ent.start < last.end:
            # Overlap — keep the longer one (or higher score)
            if (ent.end - ent.start) > (last.end - last.start):
                merged[-1] = ent
            elif (ent.end - ent.start) == (last.end - last.start) and ent.score > last.score:
                merged[-1] = ent
            # else: keep `last`
        else:
            merged.append(ent)

    return merged


def sort_entities_reverse(entities: List[Entity]) -> List[Entity]:
    """Sort entities by start offset descending — safe for in-place text replacement."""
    return sorted(entities, key=lambda e: e.start, reverse=True)
