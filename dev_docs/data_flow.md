# Data Flow & Processing Lifecycle

This document explains exactly how a piece of text is transformed as it moves through the gateway.

## Step-by-Step Example

Let's follow a single request containing PII.

**User Input:**
> "Adam (+91-9876543210) lives in Delhi. His email is adam@example.com. Write a short intro."

### 1. Detection Phase

The text is passed to the `EnsembleDetector`.
1.  **DeBERTa** finds:
    *   `Adam` (NAME, score: 0.99)
2.  **spaCy** finds:
    *   `Adam` (PERSON -> NAME, score: 0.85)
    *   `Delhi` (GPE -> LOCATION, score: 0.85)
3.  **Regex** finds:
    *   `+91-9876543210` (PHONE, score: 1.0)
    *   `adam@example.com` (EMAIL, score: 1.0)

**Conflict Resolution:**
The ensemble sees two overlaps for "Adam". It keeps the DeBERTa prediction because it has a higher confidence score. The final sorted entity list is:
```json
[
  {"value": "Adam", "label": "NAME", "start": 0, "end": 4},
  {"value": "+91-9876543210", "label": "PHONE", "start": 7, "end": 21},
  {"value": "Delhi", "label": "LOCATION", "start": 31, "end": 36},
  {"value": "adam@example.com", "label": "EMAIL", "start": 51, "end": 67}
]
```

### 2. Masking Phase

The `mask_text()` function iterates backwards (from highest start offset to lowest) so string length changes don't shift the remaining targets.

It generates two outputs.

**The Map:**
```json
{
  "[EMAIL_1]": "adam@example.com",
  "[LOCATION_1]": "Delhi",
  "[PHONE_1]": "+91-9876543210",
  "[NAME_1]": "Adam"
}
```

**The Masked String:**
> "[NAME_1] ([PHONE_1]) lives in [LOCATION_1]. His email is [EMAIL_1]. Write a short intro."

*The Map is saved to `MappingStore` keyed by `request_id`.*

### 3. LLM Generation Phase

The masked string is sent to the Groq API (e.g., LLaMA-3) along with the system prompt:
> *"IMPORTANT: The user message may contain placeholders like [NAME_1]... Do NOT modify them."*

The LLM processes this safely and returns a response:
> "Meet [NAME_1], a professional based in [LOCATION_1]. You can reach out via [EMAIL_1] or [PHONE_1]."

### 4. Unmasking Phase

The `unmask_text()` function receives the LLM response and retrieves the Map from `MappingStore`. It performs simple string replacement for every key in the map.

**Final Output:**
> "Meet Adam, a professional based in Delhi. You can reach out via adam@example.com or +91-9876543210."

The `MappingStore` then drops the map for this `request_id` to free memory.
