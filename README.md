# Turium

Turium is a local knowledge inbox. Save a note, a web page, or a document,
then ask questions about what you saved. Each chat answer lists the retrieved
sources. Click a source to read its excerpt or open the original web page.

## Run it locally

You'll need Docker with Compose and a Gemini API key. Add your key to
`backend/.env`:

```dotenv
GEMINI_API_KEY=your-key-here
```

From the project root, run:

```sh
docker compose up --build
```

Open [Turium](http://localhost:5173). Under **Sources**, save a note, paste a
direct link to a public HTML or plain-text page, or upload a PDF or supported
text file. Open **Chat** and ask a question about the saved content.

The [API docs](http://localhost:8001/docs) list the available routes.
Use `docker compose logs backend` to inspect request logs. Responses include
an `X-Request-ID` header you can use to find the matching log entry.

## How it works

React provides the source library and chat. FastAPI saves sources, extracts
their text, and splits it into chunks of up to 1,000 characters with overlap
around boundaries. This keeps chunks small and preserves nearby context when
text spans two chunks.

Gemini Embedding 2 creates 768-dimensional vectors for both chunks and
questions. PostgreSQL with pgvector stores the vectors alongside the source
records and finds the five closest chunks by cosine distance. Gemini uses
those excerpts to answer the question, and the chat saves the excerpts with
the reply so they can be opened later.

The core API routes are `POST /ingest` to save a source, `GET /items` to list
sources, and `POST /query` to ask a question and receive an answer with
numbered excerpts. If a source saves but indexing fails, the app reports that
it isn't searchable yet.

## Design tradeoffs

One database keeps source and vector storage simple. Exact vector search works
well for a small inbox, but search gets more expensive as chunks accumulate.
For a larger corpus, benchmark an approximate vector index and paginate the
source list. Indexing runs during the save request so the app can report the
outcome immediately. A larger deployment could move indexing to a durable
background queue with retry and progress tracking.
