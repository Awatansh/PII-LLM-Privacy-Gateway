"""
DeBERTa-based PII detector using Isotonic/deberta-v3-base_finetuned_ai4privacy_v2.

Runs entirely locally via HuggingFace Transformers — no API key required.
Model is downloaded (~700 MB) on first run and cached automatically.
"""

from __future__ import annotations

import logging
from typing import List

from transformers import pipeline, AutoTokenizer, AutoModelForTokenClassification

from config.settings import settings
from utils.span_utils import Entity

logger = logging.getLogger(__name__)

# ── Label mapping: ai4privacy labels → canonical PII labels ───────────
_LABEL_MAP = {
    # Names
    "FIRSTNAME": "NAME",
    "MIDDLENAME": "NAME",
    "LASTNAME": "NAME",
    "USERNAME": "USERNAME",
    # Contact
    "EMAIL": "EMAIL",
    "PHONENUMBER": "PHONE",
    "PHONE_NUMBER": "PHONE",
    "TEL": "PHONE",
    # Location
    "STREET": "ADDRESS",
    "CITY": "LOCATION",
    "STATE": "LOCATION",
    "ZIPCODE": "ZIPCODE",
    "COUNTRY": "LOCATION",
    "BUILDINGNUMBER": "ADDRESS",
    # Finance
    "CREDITCARDNUMBER": "CREDIT_CARD",
    "CREDIT_CARD_NUMBER": "CREDIT_CARD",
    "IBAN": "IBAN",
    "BIC": "BIC",
    "ACCOUNTNUMBER": "ACCOUNT",
    "BITCOINADDRESS": "CRYPTO_ADDR",
    "ETHEREUMADDRESS": "CRYPTO_ADDR",
    "LITECOINADDRESS": "CRYPTO_ADDR",
    # Identity
    "SSN": "SSN",
    "SOCIALSECURITYNUMBER": "SSN",
    "IDCARD": "ID_CARD",
    "PASSPORT": "PASSPORT",
    "DRIVERLICENSE": "LICENSE",
    "TAXID": "TAX_ID",
    "PAN": "PAN",
    "AADHAAR": "AADHAAR",
    # Digital
    "IP": "IP_ADDRESS",
    "IPADDRESS": "IP_ADDRESS",
    "IPV4": "IP_ADDRESS",
    "IPV6": "IP_ADDRESS",
    "URL": "URL",
    "USERAGENT": "USER_AGENT",
    "MAC": "MAC_ADDRESS",
    "MACADDRESS": "MAC_ADDRESS",
    # Dates & misc
    "DATE": "DATE",
    "DOB": "DOB",
    "TIME": "TIME",
    "AGE": "AGE",
    "GENDER": "GENDER",
    "ORGANIZATION": "ORG",
    "COMPANY": "ORG",
    "JOBTITLE": "JOB_TITLE",
    "JOBAREA": "JOB_AREA",
    "PREFIX": "PREFIX",
    "VEHICLEREGISTRATION": "VEHICLE_REG",
    "PASSWORD": "PASSWORD",
    "PIN": "PIN",
    "AMOUNT": "AMOUNT",
    "CURRENCYNAME": "CURRENCY",
    "CURRENCYSYMBOL": "CURRENCY",
    "CURRENCYCODE": "CURRENCY",
}


class TransformerDetector:
    """
    Wraps the DeBERTa ai4privacy model for PII detection.
    Uses HuggingFace `pipeline("token-classification")` for inference.
    """

    def __init__(self, model_name: str | None = None, device: int = -1):
        model_name = model_name or settings.DEBERTA_MODEL
        cache_dir = "./model_cache"
        logger.info("Loading DeBERTa model: %s (device=%s, cache_dir=%s) …", model_name, device, cache_dir)

        # The cache_dir parameter guarantees HuggingFace saves it locally to this folder
        # and NEVER re-downloads it if the files already exist.
        self._tokenizer = AutoTokenizer.from_pretrained(
            model_name, 
            cache_dir=cache_dir
        )
        self._model = AutoModelForTokenClassification.from_pretrained(
            model_name, 
            cache_dir=cache_dir
        )
        
        self._pipe = pipeline(
            "token-classification",
            model=self._model,
            tokenizer=self._tokenizer,
            aggregation_strategy="simple",
            device=device,
        )
        logger.info("DeBERTa model loaded successfully from local storage.")

    # ──────────────────────────────────────────────────────────
    def detect(self, text: str) -> List[Entity]:
        """Run inference and return a list of Entity objects."""
        if not text.strip():
            return []

        raw = self._pipe(text)
        entities: List[Entity] = []

        for item in raw:
            raw_label = str(item["entity_group"]).upper()
            canonical = _LABEL_MAP.get(raw_label, raw_label)
            
            start_idx = int(item["start"])
            end_idx = int(item["end"])

            entities.append(
                Entity(
                    start=start_idx,
                    end=end_idx,
                    label=canonical,
                    value=text[start_idx:end_idx],
                    source="transformer",
                    score=float(item["score"]),
                )
            )

        return entities
