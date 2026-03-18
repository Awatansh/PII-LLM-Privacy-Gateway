# System Architecture

The PII-LLM Gateway is designed to provide a secure, intermediate layer between user applications and Large Language Models (LLMs). Its primary goal is to ensure that no Personal Identifiable Information (PII) is ever transmitted to a third-party LLM provider.

## High-Level Diagram

```mermaid
graph TD
    Client[Client App / UI] -->|Raw Text| API[FastAPI Gateway]
    
    subgraph Local Environment
        API -->|1. Detect| NER[NER Ensemble]
        NER -->|Entities| Masker[Masking Engine]
        API -->|2. Mask| Masker
        
        Masker -->|Mapping| Store[(Mapping Store)]
        Masker -->|Masked Text| API
        
        subgraph NER Components
            NER --> DeBERTa[DeBERTa Transformer]
            NER --> spaCy[spaCy NER]
            NER --> Regex[Regex Engine]
        end
    end
    
    API -->|3. Generate| LLM[Groq LLM API]
    LLM -->|Masked Response| API
    
    API -->|4. Unmask| Unmasker[Unmasking Engine]
    Store -->|Mapping| Unmasker
    Unmasker -->|Final Response| API
    API -->|Result| Client
```

## Core Components

### 1. API Layer (`api/main.py`)
A FastAPI application that exposes the `/process` endpoint. It serves as the orchestrator, stringing together the detection, masking, generation, and unmasking phases.

### 2. NER Ensemble (`ner/`)
A three-tier detection system to maximize recall (catching as much PII as possible).
*   **DeBERTa (`transformer.py`)**: Uses `Isotonic/deberta-v3-base_finetuned_ai4privacy_v2` via HuggingFace's `pipeline`. This is a contextual model that catches names and sensitive data based on the surrounding text. Runs entirely locally.
*   **spaCy (`spacy_model.py`)**: A fast, CPU-optimized baseline (`en_core_web_sm`) that catches standard entity types like ORG, GPE (Locations), and PERSON.
*   **Regex Engine (`regex_rules.py`)**: A deterministic engine looking for exact string patterns (Email, Phone, PAN, Aadhaar, SSN, Credit Cards, IPs).

The `ensemble.py` aggregates these three sources and resolves overlapping spans by prioritizing longer spans and higher confidence scores.

### 3. Masking Engines (`masking/`)
*   **Masker**: Replaces original text chunks with indexed tags (e.g., `Adam` -> `[NAME_1]`). It processes text in reverse-offset order to ensure string manipulation doesn't invalidate subsequent entity offsets.
*   **Unmasker**: Simply reverses the process by executing string replacements natively.

### 4. Storage Layer (`storage/mapping_store.py`)
A thread-safe, in-memory dictionary.
*   **Key**: A unique `request_id` generated per API call.
*   **Value**: The tag-to-original-value mapping for that specific request.
Currently implemented in memory since the request is fully synchronous, but designed as an interface that could be backed by Redis for multi-tenant / asynchronous architectures.

### 5. LLM Client (`llm/client.py`)
A lightweight wrapper around the official `groq` Python SDK. It is injected with a strict System Prompt telling the LLM *not* to manipulate or translate the placeholder tags (`[NAME_1]`).
