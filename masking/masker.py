"""
Masking Engine — replaces PII spans with indexed tags like [NAME_1], [EMAIL_1].
Produces a mapping dict for later unmasking.
"""

from __future__ import annotations

from typing import Dict, List, Tuple

from utils.span_utils import Entity, sort_entities_reverse


def mask_text(text: str, entities: List[Entity]) -> Tuple[str, Dict[str, str]]:
    """
    Replace each PII span in `text` with an indexed tag.

    Returns:
        masked_text: text with PII replaced by tags
        mapping:     dict  { "[LABEL_N]": "original_value" }
    """
    if not entities:
        return text, {}

    mapping: Dict[str, str] = {}
    counter: Dict[str, int] = {}

    # Process in reverse order so earlier offsets stay valid
    for ent in sort_entities_reverse(entities):
        label = ent.label
        counter[label] = counter.get(label, 0) + 1
        tag = f"[{label}_{counter[label]}]"

        mapping[tag] = ent.value
        text = text[:ent.start] + tag + text[ent.end:]

    return text, mapping
