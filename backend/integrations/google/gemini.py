import logging
import os
from collections.abc import Sequence
from pathlib import Path

from google import genai
from google.genai.types import HttpOptions, HttpRetryOptions


SYSTEM_PROMPT_PATH = Path(__file__).with_name("system_prompt.md")
MODEL = "gemini-3.5-flash-lite"
logger = logging.getLogger(__name__)


class GeminiReplyError(RuntimeError):
    pass


def send_message(message: str, *, history: Sequence[tuple[str, str]] = ()) -> str:
    """Send a message with optional prior turns and return Gemini's reply."""
    if not message.strip():
        raise ValueError("Message must not be blank.")

    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise GeminiReplyError("GEMINI_API_KEY is missing.")

    system_prompt = SYSTEM_PROMPT_PATH.read_text(encoding="utf-8")
    model_input: str | list[dict[str, object]] = message
    if history:
        model_input = [
            {
                "type": "user_input" if role == "user" else "model_output",
                "content": [{"type": "text", "text": content}],
            }
            for role, content in [*history, ("user", message)]
        ]

    try:
        with genai.Client(
            api_key=api_key,
            http_options=HttpOptions(retry_options=HttpRetryOptions(attempts=1)),
        ) as client:
            interaction = client.interactions.create(
                model=MODEL,
                input=model_input,
                system_instruction=system_prompt,
                store=False,
                timeout=25.0,
            )
    except Exception as exc:
        logger.warning("Gemini generation failed (%s)", type(exc).__name__)
        raise GeminiReplyError("Gemini request failed.") from exc

    reply = interaction.output_text
    if not reply or not reply.strip():
        raise GeminiReplyError("Gemini returned no text.")
    return reply
