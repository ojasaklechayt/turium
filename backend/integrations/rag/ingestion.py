from dataclasses import dataclass
from html.parser import HTMLParser
from http.client import HTTPConnection, HTTPSConnection
from io import BytesIO
from ipaddress import ip_address
from pathlib import Path
import socket
from typing import Literal
from urllib.parse import urlsplit

from pypdf import PdfReader

from integrations.google.embeddings import embed_documents

MAX_SOURCE_BYTES = 2 * 1024 * 1024
CHUNK_SIZE = 1000
CHUNK_OVERLAP = 150


@dataclass(frozen=True)
class ChunkMetadata:
    item_id: int
    source_type: Literal["note", "url", "file"]
    source_location: str | None
    chunk_index: int
    start_char: int
    end_char: int


@dataclass(frozen=True)
class EmbeddedChunk:
    text: str
    metadata: ChunkMetadata
    embedding: list[float]


class PageText(HTMLParser):
    """Collect visible page text while skipping common non-content sections."""

    hidden_tags = {"head", "script", "style", "noscript", "template"}
    block_tags = {"article", "div", "p", "li", "br", "section", "h1", "h2", "h3", "tr"}

    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self.hidden: list[str] = []

    def handle_starttag(self, tag: str, attrs: list) -> None:
        if tag in self.hidden_tags:
            self.hidden.append(tag)
        elif not self.hidden and tag in self.block_tags:
            self.parts.append(" ")

    def handle_endtag(self, tag: str) -> None:
        if self.hidden and self.hidden[-1] == tag:
            self.hidden.pop()
        elif not self.hidden and tag in self.block_tags:
            self.parts.append(" ")

    def handle_data(self, data: str) -> None:
        if not self.hidden:
            self.parts.append(data)


def fetch_url(url: str) -> tuple[bytes, str]:
    parsed = urlsplit(url)
    if parsed.scheme not in {"http", "https"} or not parsed.hostname or parsed.username is not None:
        raise ValueError("Expected a public HTTP or HTTPS URL.")
    port = parsed.port or (443 if parsed.scheme == "https" else 80)
    if port != (443 if parsed.scheme == "https" else 80):
        raise ValueError("Only default HTTP and HTTPS ports are supported.")
    addresses = socket.getaddrinfo(parsed.hostname, port, type=socket.SOCK_STREAM)
    allowed = [
        address[4][0] for address in addresses
        if ip_address(address[4][0]).is_global and not ip_address(address[4][0]).is_multicast
    ]
    if not allowed:
        raise ValueError("The URL must resolve to a public address.")

    connection_type = HTTPSConnection if parsed.scheme == "https" else HTTPConnection
    connection = connection_type(parsed.hostname, port, timeout=10)
    # Connect to a checked address while retaining the hostname for TLS and Host.
    # Redirects are rejected so the destination cannot change after validation.
    connection._create_connection = lambda _, timeout, source_address: socket.create_connection(
        (allowed[0], port), timeout, source_address
    )
    try:
        path = parsed.path or "/"
        connection.request(
            "GET",
            path + ("?" + parsed.query if parsed.query else ""),
            headers={"User-Agent": "TuriumKnowledgeInbox/0.1 (+https://github.com/ojasaklechayt/turium)"},
        )
        response = connection.getresponse()
        if not 200 <= response.status < 300:
            raise ValueError(f"Source URL returned HTTP {response.status}.")
        content_type = response.headers.get_content_type()
        if content_type not in {"text/html", "text/plain"}:
            raise ValueError("The URL must return HTML or plain text.")
        data = response.read(MAX_SOURCE_BYTES + 1)
        if len(data) > MAX_SOURCE_BYTES:
            raise ValueError("The source exceeds the 2 MiB ingestion limit.")
        text = data.decode(response.headers.get_content_charset() or "utf-8", errors="replace")
    finally:
        connection.close()

    if content_type == "text/html":
        parser = PageText()
        parser.feed(text)
        text = "".join(parser.parts)
    return data, text


def read_upload(content: str, uploads_dir: Path) -> str:
    root = uploads_dir.resolve()
    path = (root / content).resolve()
    if Path(content).is_absolute() or not path.is_relative_to(root):
        raise ValueError("File path must stay inside the uploads directory.")
    suffix = path.suffix.lower()
    if suffix not in {".pdf", ".txt", ".md", ".csv", ".json", ".log"}:
        raise ValueError("Only PDFs and supported UTF-8 text files can be indexed.")
    with path.open("rb") as source:
        data = source.read(MAX_SOURCE_BYTES + 1)
    if len(data) > MAX_SOURCE_BYTES:
        raise ValueError("The source exceeds the 2 MiB ingestion limit.")
    if suffix == ".pdf":
        reader = PdfReader(BytesIO(data))
        pages = []
        extracted_size = 0
        for page in reader.pages:
            page_text = page.extract_text()
            extracted_size += len(page_text.encode("utf-8")) + 1
            if extracted_size > MAX_SOURCE_BYTES:
                raise ValueError("The extracted text exceeds the 2 MiB ingestion limit.")
            pages.append(page_text)
        return "\n".join(pages)
    return data.decode("utf-8-sig")


def chunk_text(text: str) -> list[tuple[int, int]]:
    # Offsets refer to normalized text. Prefer word boundaries and overlap
    # adjacent chunks so information near a split remains searchable.
    spans = []
    start = 0
    while start < len(text):
        end = min(start + CHUNK_SIZE, len(text))
        if end < len(text):
            split = text.rfind(" ", start + CHUNK_SIZE // 2, end)
            if split != -1:
                end = split
        spans.append((start, end))
        if end == len(text):
            break
        next_start = end - CHUNK_OVERLAP
        boundary = text.find(" ", next_start, end)
        start = boundary + 1 if boundary != -1 else next_start
    return spans


def ingest_source(
    item_id: int,
    source_type: Literal["note", "url", "file"],
    content: str,
    *,
    uploads_dir: Path | None = None,
    page_text: str | None = None,
) -> list[EmbeddedChunk]:
    """Read a saved item's content and return chunks ready for vector storage."""
    if source_type == "note":
        raw_text = content
    elif source_type == "url" and page_text is not None:
        raw_text = page_text
    elif source_type == "file" and uploads_dir is not None:
        raw_text = read_upload(content, uploads_dir)
    else:
        raise ValueError("Expected a note, fetched URL text, or file with an uploads directory.")

    text = " ".join(raw_text.split())
    if not text:
        raise ValueError("The source contains no text to embed.")
    spans = chunk_text(text)
    chunks = [text[start:end] for start, end in spans]
    metadata = [
        ChunkMetadata(item_id, source_type, None if source_type == "note" else content, index, start, end)
        for index, (start, end) in enumerate(spans)
    ]

    vectors = embed_documents(chunks)
    return [
        EmbeddedChunk(chunk, meta, vector)
        for chunk, meta, vector in zip(chunks, metadata, vectors, strict=True)
    ]
