"""
PII-LLM Gateway — FastAPI application.

Pipeline:  detect PII → mask → LLM (Groq) → unmask → return
"""

from __future__ import annotations

import logging
import uuid
from contextlib import asynccontextmanager
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from config.settings import settings
from ner.ensemble import EnsembleDetector
from masking.masker import mask_text
from masking.unmasker import unmask_text
from storage.mapping_store import mapping_store
from llm.client import LLMClient

# ── Logging ──────────────────────────────────────────────────
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO),
    format="%(asctime)s  %(levelname)-8s  %(name)s  %(message)s",
)
logger = logging.getLogger(__name__)

# ── Globals (populated on startup) ───────────────────────────
ensemble: EnsembleDetector | None = None
llm_client: LLMClient | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Load heavy models once at startup."""
    global ensemble, llm_client
    logger.info("🚀 Starting PII-LLM Gateway …")

    ensemble = EnsembleDetector()
    llm_client = LLMClient()

    logger.info("✅ All models loaded. Gateway is ready.")
    yield
    logger.info("🛑 Shutting down PII-LLM Gateway.")


# ── App ──────────────────────────────────────────────────────
app = FastAPI(
    title="PII-LLM Gateway",
    description="Detects and masks PII before sending text to an LLM, then unmasks the response.",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# ── Request / Response schemas ───────────────────────────────
class ProcessRequest(BaseModel):
    text: str
    system_prompt: Optional[str] = None


class EntityOut(BaseModel):
    start: int
    end: int
    label: str
    value: str
    source: str


class ProcessResponse(BaseModel):
    request_id: str
    original_input: str
    masked_input: str
    entities_detected: List[EntityOut]
    llm_response_masked: str
    final_response: str


# ── Endpoints ────────────────────────────────────────────────
@app.get("/health")
async def health():
    return {"status": "ok", "model": settings.GROQ_MODEL}


@app.post("/process", response_model=ProcessResponse)
async def process(req: ProcessRequest):
    """
    Full pipeline:
      1. Detect PII (NER ensemble)
      2. Mask text
      3. Store mapping
      4. Send masked text to LLM
      5. Unmask LLM response
      6. Return everything
    """
    if not req.text.strip():
        raise HTTPException(status_code=400, detail="Input text must not be empty.")

    request_id = str(uuid.uuid4())
    logger.info("[%s] Processing request (%d chars)", request_id, len(req.text))

    # 1. Detect
    entities = ensemble.detect(req.text)
    logger.info("[%s] Detected %d PII entities", request_id, len(entities))

    # 2. Mask
    masked_text, mapping = mask_text(req.text, entities)
    logger.info("[%s] Masked text: %s", request_id, masked_text[:120])

    # 3. Store mapping
    mapping_store.save(request_id, mapping)

    # 4. LLM
    llm_response_masked = llm_client.generate(
        masked_prompt=masked_text,
        system_prompt=req.system_prompt,
    )
    logger.info("[%s] LLM responded (%d chars)", request_id, len(llm_response_masked))

    # 5. Unmask
    final_response = unmask_text(llm_response_masked, mapping)

    # 6. Cleanup mapping (single-request mode)
    mapping_store.delete(request_id)

    return ProcessResponse(
        request_id=request_id,
        original_input=req.text,
        masked_input=masked_text,
        entities_detected=[
            EntityOut(
                start=e.start,
                end=e.end,
                label=e.label,
                value=e.value,
                source=e.source,
            )
            for e in entities
        ],
        llm_response_masked=llm_response_masked,
        final_response=final_response,
    )


# ── Run directly ─────────────────────────────────────────────
if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "api.main:app",
        host=settings.HOST,
        port=settings.PORT,
        reload=True,
    )
