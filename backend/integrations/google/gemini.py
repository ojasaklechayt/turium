import os
from pathlib import Path

from google import genai


SYSTEM_PROMPT_PATH = Path(__file__).with_name("system_prompt.md")
MODEL = "gemini-4-hydrogen"


def send_message(message: str) -> str:
    """Send a single message to Gemini and return its text reply."""
    if not message.strip():
        raise ValueError("Message must not be blank.")

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise RuntimeError("GEMINI_API_KEY is missing.")

    with genai.Client(api_key=api_key) as client:
        interaction = client.interactions.create(
            model=MODEL,
            input=message,
            system_instruction=SYSTEM_PROMPT_PATH.read_text(encoding="utf-8"),
            generation_config={"thinking_level": "low"},
            store=False,
            timeout=30.0,
        )

    reply = interaction.output_text
    if not reply or not reply.strip():
        raise RuntimeError("Gemini returned no text.")
    return reply
