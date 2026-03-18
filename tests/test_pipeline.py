"""
Unit tests for the PII-LLM Gateway pipeline.
Tests regex detection, masking, and unmasking (no model downloads needed).
"""

import sys
import os

# Ensure project root is on the path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from utils.span_utils import Entity, resolve_conflicts
from ner.regex_rules import RegexDetector
from masking.masker import mask_text
from masking.unmasker import unmask_text
from storage.mapping_store import MappingStore


# ═══════════════════════════════════════════════════════════════
# Regex Detector Tests
# ═══════════════════════════════════════════════════════════════

class TestRegexDetector:
    def setup_method(self):
        self.detector = RegexDetector()

    def test_email_detection(self):
        text = "Contact adam@example.com for details"
        entities = self.detector.detect(text)
        emails = [e for e in entities if e.label == "EMAIL"]
        assert len(emails) >= 1
        assert emails[0].value == "adam@example.com"

    def test_phone_detection(self):
        text = "Call me at +91-9876543210"
        entities = self.detector.detect(text)
        phones = [e for e in entities if e.label == "PHONE"]
        assert len(phones) >= 1

    def test_pan_detection(self):
        text = "My PAN is ABCDE1234F"
        entities = self.detector.detect(text)
        pans = [e for e in entities if e.label == "PAN"]
        assert len(pans) == 1
        assert pans[0].value == "ABCDE1234F"

    def test_aadhaar_detection(self):
        text = "Aadhaar number: 1234 5678 9012"
        entities = self.detector.detect(text)
        aadhaar = [e for e in entities if e.label == "AADHAAR"]
        assert len(aadhaar) >= 1

    def test_ip_detection(self):
        text = "Server IP is 192.168.1.100"
        entities = self.detector.detect(text)
        ips = [e for e in entities if e.label == "IP_ADDRESS"]
        assert len(ips) == 1
        assert ips[0].value == "192.168.1.100"

    def test_ssn_detection(self):
        text = "SSN: 123-45-6789"
        entities = self.detector.detect(text)
        ssns = [e for e in entities if e.label == "SSN"]
        assert len(ssns) == 1

    def test_no_false_positives_on_clean_text(self):
        text = "The weather is nice today."
        entities = self.detector.detect(text)
        # May have some minor matches, but nothing labeled as EMAIL/PAN/SSN
        critical = [e for e in entities if e.label in ("EMAIL", "PAN", "SSN")]
        assert len(critical) == 0


# ═══════════════════════════════════════════════════════════════
# Masking Tests
# ═══════════════════════════════════════════════════════════════

class TestMasking:
    def test_single_entity(self):
        text = "Adam wants medication"
        entities = [Entity(start=0, end=4, label="NAME", value="Adam", source="test")]
        masked, mapping = mask_text(text, entities)

        assert "Adam" not in masked
        assert "[NAME_1]" in masked
        assert mapping["[NAME_1]"] == "Adam"

    def test_multiple_entities_same_label(self):
        text = "Adam and Eve went home"
        entities = [
            Entity(start=0, end=4, label="NAME", value="Adam", source="test"),
            Entity(start=9, end=12, label="NAME", value="Eve", source="test"),
        ]
        masked, mapping = mask_text(text, entities)

        assert "Adam" not in masked
        assert "Eve" not in masked
        assert len(mapping) == 2

    def test_mixed_labels(self):
        text = "Adam (adam@mail.com) lives in Delhi"
        entities = [
            Entity(start=0, end=4, label="NAME", value="Adam", source="test"),
            Entity(start=6, end=19, label="EMAIL", value="adam@mail.com", source="test"),
            Entity(start=30, end=35, label="LOCATION", value="Delhi", source="test"),
        ]
        masked, mapping = mask_text(text, entities)

        assert "Adam" not in masked
        assert "adam@mail.com" not in masked
        assert "Delhi" not in masked
        assert "[NAME_1]" in masked
        assert "[EMAIL_1]" in masked
        assert "[LOCATION_1]" in masked

    def test_empty_entities(self):
        text = "Nothing to mask here"
        masked, mapping = mask_text(text, [])
        assert masked == text
        assert mapping == {}


# ═══════════════════════════════════════════════════════════════
# Unmasking Tests
# ═══════════════════════════════════════════════════════════════

class TestUnmasking:
    def test_basic_unmasking(self):
        text = "[NAME_1] should consult a doctor"
        mapping = {"[NAME_1]": "Adam"}
        result = unmask_text(text, mapping)
        assert result == "Adam should consult a doctor"

    def test_multiple_tags(self):
        text = "[NAME_1] sent an email to [EMAIL_1]"
        mapping = {"[NAME_1]": "Adam", "[EMAIL_1]": "adam@mail.com"}
        result = unmask_text(text, mapping)
        assert "Adam" in result
        assert "adam@mail.com" in result

    def test_roundtrip(self):
        """Mask → unmask should recover the original text (for simple cases)."""
        original = "Adam lives in Delhi"
        entities = [
            Entity(start=0, end=4, label="NAME", value="Adam", source="test"),
            Entity(start=14, end=19, label="LOCATION", value="Delhi", source="test"),
        ]
        masked, mapping = mask_text(original, entities)
        restored = unmask_text(masked, mapping)
        assert restored == original


# ═══════════════════════════════════════════════════════════════
# Span Conflict Resolution
# ═══════════════════════════════════════════════════════════════

class TestConflictResolution:
    def test_non_overlapping(self):
        entities = [
            Entity(start=0, end=4, label="NAME", value="Adam", source="a"),
            Entity(start=10, end=15, label="NAME", value="Smith", source="b"),
        ]
        result = resolve_conflicts(entities)
        assert len(result) == 2

    def test_overlapping_keep_longer(self):
        entities = [
            Entity(start=0, end=4, label="NAME", value="Adam", source="a"),
            Entity(start=0, end=10, label="NAME", value="Adam Smith", source="b"),
        ]
        result = resolve_conflicts(entities)
        assert len(result) == 1
        assert result[0].value == "Adam Smith"

    def test_identical_spans(self):
        entities = [
            Entity(start=0, end=4, label="NAME", value="Adam", source="a", score=0.8),
            Entity(start=0, end=4, label="NAME", value="Adam", source="b", score=0.95),
        ]
        result = resolve_conflicts(entities)
        assert len(result) == 1
        assert result[0].score == 0.95


# ═══════════════════════════════════════════════════════════════
# Mapping Store
# ═══════════════════════════════════════════════════════════════

class TestMappingStore:
    def test_save_and_get(self):
        store = MappingStore()
        store.save("req-1", {"[NAME_1]": "Adam"})
        assert store.get("req-1") == {"[NAME_1]": "Adam"}

    def test_delete(self):
        store = MappingStore()
        store.save("req-1", {"[NAME_1]": "Adam"})
        store.delete("req-1")
        assert store.get("req-1") is None

    def test_missing_key(self):
        store = MappingStore()
        assert store.get("nonexistent") is None
