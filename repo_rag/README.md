# Personal Codebase & Architecture Q&A (Local RAG)

A 100% local Retrieval-Augmented Generation (RAG) tool built with **Python**, **ChromaDB**, and **Ollama**. Unlike standard code-search tools, it indexes **Git commit history**, **Markdown documentation**, and **source code** together—allowing you to ask *why* architectural decisions were made, with exact commit hash and file citations.

## Features
- **Multi-Source Indexing:** Separates Git commits, docs, and source code with metadata tagging.
- **Metadata Filtering:** Prefix queries with `/commit`, `/doc`, or `/code` to narrow retrieval.
- **Fully Local & Private:** Uses Ollama (`nomic-embed-text` + `qwen2.5-coder:7b`) with zero cloud API calls.
- **Grounded Citations:** Strictly instructs the LLM to cite exact commit hashes and file paths.

## Tech Stack
- **Embeddings & LLM:** [Ollama](https://ollama.com/)
- **Vector Store:** [ChromaDB](https://www.trychroma.com/) (persistent local storage)
- **Git Extraction:** [GitPython](https://gitpython.readthedocs.io/)

## Quick Start

### 1. Prerequisites
- Python 3.10+
- [Ollama](https://ollama.com/) installed and running locally
- Pull the required models:
  ```bash
  ollama pull nomic-embed-text
  ollama pull qwen2.5-coder:7b