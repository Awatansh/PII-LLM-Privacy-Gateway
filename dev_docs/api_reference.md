# API Reference

The FastAPI server exposes two endpoints. By default, it runs on `http://127.0.0.1:8000`.

Interactive Swagger UI docs are automatically hosted at: `http://127.0.0.1:8000/docs`

---

## 1. Process Request
*The main endpoint for the PII-LLM pipeline.*

**Endpoint:** `POST /process`

### Request Payload (`application/json`)
```json
{
  "text": "The raw user input containing PII.",
  "system_prompt": "Optional system instructions for the LLM. Determines personality/task."
}
```

### Response Payload (`application/json`)
```json
{
  "request_id": "a1b2c3d4-e5f6-7890-1234-567890abcdef",
  "original_input": "...",
  "masked_input": "...",
  "llm_response_masked": "...",
  "final_response": "The actual text to display to the user.",
  "entities_detected": [
    {
      "start": 0,
      "end": 4,
      "label": "NAME",
      "value": "Adam",
      "source": "spacy"
    }
  ]
}
```

### Errors
*   `400 Bad Request`: Rejects empty strings.
*   `500 Internal Server Error`: LLM timeout, Groq API Key missing, etc.

---

## 2. Health Check
*Used for load balancers or docker health checks.*

**Endpoint:** `GET /health`

### Response Payload
```json
{
  "status": "ok",
  "model": "llama-3.3-70b-versatile"
}
```
