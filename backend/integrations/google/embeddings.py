import os

from google import genai
from google.genai import types

MODEL = "gemini-embedding-001"
DIMENSIONS = 768
BATCH_SIZE = 32


def embed_documents(texts: list[str]) -> list[list[float]]:
    """Return one retrieval embedding per input, in input order."""
    return _embed(texts, "RETRIEVAL_DOCUMENT")


def embed_query(question: str) -> list[float]:
    return _embed([question], "RETRIEVAL_QUERY")[0]


def _embed(texts: list[str], task_type: str) -> list[list[float]]:
    if not texts:
        return []
    vectors = []
    config = types.EmbedContentConfig(task_type=task_type, output_dimensionality=DIMENSIONS)
    with genai.Client(
        api_key=os.environ["GEMINI_API_KEY"],
        http_options=types.HttpOptions(timeout=25_000),
    ) as client:
        for start in range(0, len(texts), BATCH_SIZE):
            batch = texts[start : start + BATCH_SIZE]
            response = client.models.embed_content(model=MODEL, contents=batch, config=config)
            embeddings = response.embeddings or []
            if len(embeddings) != len(batch):
                raise RuntimeError("Gemini returned an unexpected number of embeddings.")
            for embedding in embeddings:
                values = embedding.values or []
                norm = sum(value * value for value in values) ** 0.5
                if len(values) != DIMENSIONS or not norm:
                    raise RuntimeError("Gemini returned an invalid embedding.")
                vectors.append([value / norm for value in values])
    return vectors
