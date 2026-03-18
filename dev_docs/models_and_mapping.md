# Models & Mapping Architecture

This living document details the specific Machine Learning models used in the PII-LLM Gateway, their exact roles in the detection ensemble, and the technical mechanisms powering the Masking/Unmasking mapping logic securely.

---

## 1. The Detection Ensemble

To ensure maximum recall (identifying as much Personal Identifiable Information as possible before it reaches the cloud), the system unifies three distinct detection philosophies into one ensemble.

### A. Contextual Transformer: DeBERTa
**Model:** `Isotonic/deberta-v3-base_finetuned_ai4privacy_v2`
**Framework:** HuggingFace `transformers`

DeBERTa (Decoding-enhanced BERT with disentangled attention) acts as the "smart" core of the detection layer. It has been fine-tuned on the massive *ai4privacy* dataset, allowing it to detect 54 distinct classes of PII. 

**Why we use it:** Unlike rigid rules, DeBERTa understands *context*. If a user says, "Tell Washington to meet me at Washington," DeBERTa can distinguish that the first "Washington" is a `NAME` while the second is a `LOCATION` based purely on sentence structure.

**Implementation Details:**
*   Runs 100% locally via the HuggingFace `pipeline("token-classification")`.
*   The raw labels (e.g., `FIRSTNAME`, `LASTNAME`) are collapsed into canonical categories (e.g., `NAME`) for uniform masking.

### B. Speedy Statistical Baseline: spaCy NER
**Model:** `en_core_web_sm`
**Framework:** `spacy`

spaCy provides a lightning-fast, CPU-optimized Named Entity Recognition (NER) pipeline. 

**Why we use it:** While DeBERTa is highly accurate, it can sometimes miss generic organizational names or obscure locations. spaCy acts as a very fast safety net designed primarily for broad statistical entity extraction rather than strict privacy compliance.

**Implementation Details:**
*   We specifically filter spaCy's output to only capture PII-relevant tags: `PERSON` (mapped to `NAME`), `ORG` (mapped to `ORG`), and `GPE/LOC/FAC` (mapped to `LOCATION`).
*   It ignores non-PII tags like `CARDINAL` or `PERCENT`.

### C. Deterministic Engine: Regex
**Framework:** Python `re`

Regular expressions provide zero-shot, 100% deterministic matching for highly structured data formats.

**Why we use it:** Neural networks can occasionally hallucinate or miss formatted strings if they were underrepresented in training data. Regex ensures that strings like Emails, Phone Numbers, Credit Cards, SSNs, IP Addresses, Indian PANs, and Aadhaar numbers are never missed.

---

## 2. LLM Generation: Groq

**Model:** `llama-3.3-70b-versatile` (configurable via `.env`)
**Provider:** API (Groq)

Once the local ensemble has detected and the Masker has obscured the PII, the sanitized text is forwarded to Groq for Large Language Model inference.

**Why we use Groq:** Groq utilizes specialized LPU (Language Processing Unit) hardware to deliver blazing-fast inference speeds (often over 800 tokens per second). This ensures minimal latency overhead for the gateway.

**The Crucial System Prompt:**
To ensure the LLM understands how to process masked text, we inject a rigid system prompt:
> *"IMPORTANT: The user message may contain placeholders like [NAME_1], [EMAIL_1], etc. Do NOT modify, remove, or reveal these placeholders. Treat them as opaque references and include them as-is in your response."*

---

## 3. The Mapping & Masking Logic

The Gateway must convert `Adam` to `[NAME_1]` safely, and later restore `[NAME_1]` to `Adam`, even if the string length changes dramatically.

### The Masking Process (`masker.py`)
1.  **Conflict Resolution:** If DeBERTa and spaCy both detect "Adam Smith", the Ensemble keeps the longest span or the highest confidence score to prevent overlapping replacements.
2.  **Reverse-Offset Replacement:** The engine processes the detected entities from the **end** of the sentence to the **beginning**. Let's assume a sentence has PII at index `10` and index `50`. If we replace the PII at index `10` first, the string length changes, and the original pointer for index `50` is suddenly corrupted! Processing in reverse ensures that early character indexes remain perfectly intact.
3.  **Indexing:** The Masker keeps a counter per canonical label to generate tags like `[NAME_1]`, `[NAME_2]`, `[EMAIL_1]`.

### The State Map (`mapping_store.py`)
Because APIs are stateless, the Gateway must remember what `[NAME_1]` refers to until the LLM responds.
*   The mapping (e.g., `{"[NAME_1]": "Adam"}`) is saved to a thread-safe, in-memory dictionary.
*   It is keyed by a unique `request_id` (a UUID parsed at the start of the FastAPI endpoint).

### The Unmasking Process (`unmasker.py`)
1.  The Groq LLM returns text containing strings like: *"I recommend that [NAME_1] updates his profile..."*
2.  The API retrieves the specific map for the `request_id` from the `MappingStore`.
3.  Simple string replacement iterates through the map keys, injecting the real PII back into the text.
4.  The map for that `request_id` is permanently deleted to free memory and ensure strict data security.
