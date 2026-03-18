# PII-LLM Privacy Gateway 🛡️

A secure, high-performance API Gateway designed to detect and mask Personally Identifiable Information (PII) before sending prompts to Large Language Models. 

This guarantees that **zero sensitive user data ever touches third-party LLM cloud providers**, ensuring strict compliance with HIPAA, GDPR, and enterprise data privacy regulations.

![Architecture Flow](https://img.shields.io/badge/Architecture-Local_NER_+_Cloud_LLM-indigo)
![FastAPI](https://img.shields.io/badge/Backend-FastAPI-009688?logo=fastapi)
![Groq](https://img.shields.io/badge/LLM-Groq_Llama3-f55036)

---

## 🔮 How It Works

1.  **Detect:** An ensemble of local, open-source models (DeBERTa Transformer, spaCy, and Regex) scans the user's input for names, emails, IDs, credit cards, and more.
2.  **Mask:** The sensitive data is stripped out and replaced with indexed tags (e.g., `Adam` becomes `[NAME_1]`). The system memorizes this mapping locally.
3.  **Generate:** The sanitized, safe text is sent to a lightning-fast Groq LLM (e.g., Llama-3).
4.  **Unmask:** When the LLM responds with the tags, the Gateway intercepts the response, matches the mapping, and restores the original PII seamlessly before returning the final response to the user.

---

## ⚡ Quickstart

### 1. Prerequisites
Ensure you have Python 3.10+ installed.

### 2. Setup
Clone the repository and install the dependencies into a virtual environment:

```bash
# Create and activate virtual environment
python -m venv venv
venv\Scripts\activate   # Windows
# source venv/bin/activate  # macOS/Linux

# Install requirements
pip install -r requirements.txt

# Download local spaCy model
python -m spacy download en_core_web_sm
```

### 3. Configuration
Copy the `.env.example` file to `.env` and configure your keys:
```bash
cp .env.example .env
```
Inside `.env`, insert your Groq API key:
```env
GROQ_API_KEY=gsk_your_groq_api_key_here
GROQ_MODEL=llama-3.3-70b-versatile
```

### 4. Run the API Server
```bash
python -m uvicorn api.main:app --reload --port 8000
```
*Note: The first launch will take a minute or two to download the DeBERTa model weights locally. Subsequent launches will be instant.*

### 5. Run the Interactive UI
In a separate terminal (with the venv activated), launch the beautiful Gradio visualizer:
```bash
python ui/app.py
```
Open your browser to `http://127.0.0.1:7860` to test the pipeline interactively!

---

## 📚 Developer Documentation

Extensive documentation is available in the `dev_docs/` folder:

*   [**Architecture Overview**](dev_docs/architecture.md): The system diagram and core components.
*   [**Data Flow Lifecycle**](dev_docs/data_flow.md): Tracing a request step-by-step through the pipeline.
*   [**Models & Mapping**](dev_docs/models_and_mapping.md): Deep-dive into DeBERTa, spaCy, Groq, and the reverse-offset masking logic.
*   [**API Reference**](dev_docs/api_reference.md): JSON schemas for the FastAPI endpoints.
*   [**Development Guide**](dev_docs/development_guide.md): Instructions on adding new Regex patterns or scaling the storage layer.

---

## 🧪 Running Tests

The application includes a rigorous `pytest` suite ensuring the NER ensemble properly resolves span conflicts, masks reliably, and unmasks safely.

```bash
python -m pytest tests/ -v
```
