"""
Regex / rule-based PII detector for deterministic patterns:
  email, phone, PAN, Aadhaar, credit card, SSN, IP address.
"""

from __future__ import annotations

import re
from typing import List

from utils.span_utils import Entity

# ── Compiled patterns ─────────────────────────────────────────
_PATTERNS: List[tuple[str, re.Pattern]] = [
    # Email
    ("EMAIL", re.compile(
        r"[a-zA-Z0-9._%+\-]+@[a-zA-Z0-9.\-]+\.[a-zA-Z]{2,}",
    )),

    # Phone — international / Indian
    ("PHONE", re.compile(
        r"(?:\+?\d{1,3}[\s\-]?)?"          # country code
        r"(?:\(?\d{2,5}\)?[\s\-]?)?"        # area code
        r"\d{3,5}[\s\-]?\d{3,5}"            # main number
    )),

    # Indian PAN  (ABCDE1234F)
    ("PAN", re.compile(
        r"\b[A-Z]{5}\d{4}[A-Z]\b",
    )),

    # Indian Aadhaar  (1234 5678 9012)
    ("AADHAAR", re.compile(
        r"\b\d{4}[\s\-]?\d{4}[\s\-]?\d{4}\b",
    )),

    # Credit card  (groups of 4 digits separated by space/dash)
    ("CREDIT_CARD", re.compile(
        r"\b(?:\d{4}[\s\-]?){3}\d{4}\b",
    )),

    # US SSN  (123-45-6789)
    ("SSN", re.compile(
        r"\b\d{3}[\-]\d{2}[\-]\d{4}\b",
    )),

    # IPv4 address
    ("IP_ADDRESS", re.compile(
        r"\b(?:\d{1,3}\.){3}\d{1,3}\b",
    )),

    # IPv6 (simplified)
    ("IP_ADDRESS", re.compile(
        r"\b(?:[0-9a-fA-F]{1,4}:){7}[0-9a-fA-F]{1,4}\b",
    )),
]


class RegexDetector:
    """Deterministic PII detection via compiled regular expressions."""

    def detect(self, text: str) -> List[Entity]:
        """Scan `text` against all patterns and return matched entities."""
        if not text.strip():
            return []

        entities: List[Entity] = []
        for label, pattern in _PATTERNS:
            for match in pattern.finditer(text):
                entities.append(
                    Entity(
                        start=match.start(),
                        end=match.end(),
                        label=label,
                        value=match.group(),
                        source="regex",
                        score=1.0,  # deterministic = full confidence
                    )
                )
        return entities
