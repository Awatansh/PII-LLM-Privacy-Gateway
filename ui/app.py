"""
Gradio UI for the PII-LLM Gateway.
Connects to the FastAPI backend running on port 8000.
"""

import os
import httpx
import gradio as gr

API_URL = os.getenv("API_URL", "http://localhost:8000/process")

def process_text(text: str, system_prompt: str):
    """Send text to FastAPI backend and format response for Gradio."""
    if not text.strip():
        return "Please enter some text.", "", "", ""

    payload = {
        "text": text,
        "system_prompt": system_prompt if system_prompt.strip() else None
    }

    try:
        response = httpx.post(API_URL, json=payload, timeout=30.0)
        response.raise_for_status()
        data = response.json()

        # Format entities for display
        entities = data.get("entities_detected", [])
        if entities:
            ents_display = "\n".join([f"• [{e['label']}] {e['value']} (via {e['source']})" for e in entities])
        else:
            ents_display = "No PII detected."

        return (
            data.get("masked_input", ""),
            ents_display,
            data.get("llm_response_masked", ""),
            data.get("final_response", "")
        )

    except httpx.HTTPStatusError as e:
        err_msg = f"HTTP Error {e.response.status_code}: {e.response.text}"
        return err_msg, "", "", ""
    except Exception as e:
        return f"Error connecting to backend: {str(e)}\n\nIs the FastAPI server running on port 8000?", "", "", ""

# ─── UI Layout ─────────────────────────────────────────────────────────────
with gr.Blocks(theme=gr.themes.Soft(primary_hue="indigo", secondary_hue="blue")) as demo:
    gr.Markdown(
        """
        # 🛡️ PII-LLM Privacy Gateway
        This interface demonstrates the end-to-end flow: **Detect PII → Mask → Groq LLM → Unmask**. 
        No sensitive data is ever sent to the LLM.
        """
    )

    with gr.Row():
        # Left column: Inputs
        with gr.Column(scale=1):
            gr.Markdown("### 1. Input")
            input_text = gr.Textbox(
                label="User Text (with PII)",
                placeholder="e.g. Adam lives in London. His email is adam@example.com...",
                lines=5
            )
            system_prompt = gr.Textbox(
                label="System Prompt (Optional)",
                placeholder="Instructions for the LLM...",
                lines=2
            )
            submit_btn = gr.Button("Process Securely", variant="primary")

        # Right column: Outputs & Intermediates
        with gr.Column(scale=1):
            gr.Markdown("### 2. Detection & Masking")
            with gr.Accordion("View Detected PII", open=False):
                detected_entities = gr.Textbox(label="Detected Entities", interactive=False, lines=4)
            masked_input = gr.Textbox(label="Masked Prompt (Sent to LLM)", interactive=False, lines=3)

            gr.Markdown("### 3. LLM Response")
            masked_llm_response = gr.Textbox(label="Raw LLM Response (Still Masked)", interactive=False, lines=3)
            
            gr.Markdown("### 4. Final Output")
            final_output = gr.Textbox(label="Unmasked Final Response", interactive=False, lines=5)

    # Examples to click on
    gr.Examples(
        examples=[
            [
                "Adam (adam@email.com, +44 20 7123 4567) lives in London. His credit card is 4532 1234 5678 9010. Write an intro for him.",
                "You are an assistant writing brief introductions."
            ],
            [
                "Patient Sarah Jenkins reported a severe headache yesterday. Her SSN is 123-45-6789. What are common causes?",
                "Provide medical information without diagnosing."
            ]
        ],
        inputs=[input_text, system_prompt]
    )

    # Event binding
    submit_btn.click(
        fn=process_text,
        inputs=[input_text, system_prompt],
        outputs=[masked_input, detected_entities, masked_llm_response, final_output]
    )


if __name__ == "__main__":
    print("Starting Gradio UI on port 7860...")
    demo.launch(server_port=7860, share=False)
