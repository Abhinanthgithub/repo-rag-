#### `ARCHITECTURE.md`
Create `ARCHITECTURE.md` to document your design decisions (great for technical interviews and portfolio reviews):
```markdown
# System Architecture

## Overview
The application follows a two-stage local RAG pipeline: **Offline Ingestion** and **Online Querying**.

1. **Ingestion (`src/ingest.py`)**
   - Reads up to N commits using `GitPython` (`type: "commit"`).
   - Walks the repository tree ignoring build/cache artifacts (`type: "doc"` for `.md`, `type: "code"` for source files).
   - Chunks file text with overlapping sliding windows (`chunk_size=1200`, `overlap=200`).
   - Generates dense embeddings via Ollama (`nomic-embed-text`) and upserts them into ChromaDB.

2. **Querying (`src/query.py`)**
   - Embeds the user's question with the same embedding model.
   - Applies an optional ChromaDB `where` filter (`{"type": "commit" | "doc" | "code"}`).
   - Injects the top-K retrieved documents with explicit source headers into the system prompt for grounded generation.

## Key Design Decisions
- **Local-First Embeddings:** Chosen to keep proprietary source code completely offline.
- **Metadata Separation:** Prevents boilerplate code from drowning out high-signal commit messages and design docs during semantic retrieval.