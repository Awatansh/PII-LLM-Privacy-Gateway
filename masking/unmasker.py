"""
Unmasking Engine — restores original PII values from tags in the LLM response.
"""

from __future__ import annotations

from typing import Dict


def unmask_text(text: str, mapping: Dict[str, str]) -> str:
    """
    Replace every tag (e.g. [NAME_1]) in `text` with its original value
    from the mapping dict.
    """
    for tag, original_value in mapping.items():
        text = text.replace(tag, original_value)
    return text
