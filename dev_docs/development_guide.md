# Development & Extension Guide

This guide covers how to work with the codebase locally and how to add new capabilities.

## Local Setup

1.  **Environment**
    ```bash
    python -m venv venv
    venv\Scripts\activate  # Windows
    source venv/bin/activate  # Mac/Linux
    ```
2.  **Dependencies**
    ```bash
    pip install -r requirements.txt
    python -m spacy download en_core_web_sm
    ```
3.  **Run Tests**
    The test suite focuses on the core pipeline logic (regex, masking logic) and does not require LLM API keys or heavy Transformers downloads.
    ```bash
    python -m pytest tests/ -v
    ```

## Adding New NER Patterns

If you want to catch a new specific type of ID or data locally, the easiest way is to add a Regex pattern.

Open `ner/regex_rules.py` and add a new tuple to `_PATTERNS`:

```python
_PATTERNS = [
    # ... existing patterns ...
    
    # New: Custom Employee ID (Format: EMP-12345)
    ("EMPLOYEE_ID", re.compile(
        r"\bEMP-\d{5}\b"
    )),
]
```
The Ensemble will automatically pick this up, resolve conflicts, and the Masker will create a tag called `[EMPLOYEE_ID_1]`.

## Changing the LLM Model

The system uses Groq for blazing-fast inference. To change the model (e.g., to Mixtral or Gemma):

1.  Open `.env`
2.  Update the `GROQ_MODEL` variable:
    ```env
    GROQ_MODEL=mixtral-8x7b-32768
    ```
3. Restart the server.

*Note: The model must support the standard OpenAI-compatible chat completions JSON schema, which the Groq Python SDK does by default.*

## Scaling the Storage Layer

Currently, `storage/mapping_store.py` uses a thread-safe Python dictionary. This works perfectly for a single FastAPI worker.

If you deploy this behind Gunicorn with multiple workers (e.g., `uvicorn ... --workers 4`), the workers will NOT share memory.

To scale:
1.  Install `redis`.
2.  Modify `MappingStore.save()`, `get()`, and `delete()` to push/pull the JSON dictionary to the Redis cache, using `request_id` as the Redis Key.
