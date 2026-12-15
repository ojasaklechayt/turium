import json
from collections.abc import Sequence

from integrations.google.gemini import send_message


def answer_with_sources(
    question: str,
    snippets: list[str],
    *,
    history: Sequence[tuple[str, str]] = (),
) -> str:
    excerpts = [{"number": index, "text": snippet} for index, snippet in enumerate(snippets, 1)]
    query = json.dumps({"question": question, "excerpts": excerpts}, ensure_ascii=False)
    return send_message(
        "Answer this knowledge inbox query using its numbered excerpts.\n" + query,
        history=history,
    )
