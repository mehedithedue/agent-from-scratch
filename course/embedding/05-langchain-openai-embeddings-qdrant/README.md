# Updated Conversational RAG: LangChain + LangGraph

This version removes `langchain-community` and `PyPDFLoader`. PDF text is read with the standalone `pypdf` library and converted to LangChain `Document` objects. Chunking, embeddings, vector storage, retrieval, prompts, and model calls use maintained LangChain integration packages. Conversation memory uses LangGraph's `InMemorySaver` checkpointer instead of the deprecated `RunnableWithMessageHistory`.

## Files
- `requirements.txt` - dependencies; intentionally does not include `langchain-community`.
- `.env.example` - copy this to `.env` and configure your LLM.
- `ingest.py` - run when you add or change PDFs.
- `chat.py` - run for interactive conversational RAG.
- `documents/hr_policy.pdf` - fictional sample source PDF.

## Setup (Windows PowerShell, Python 3.12)

From the project folder:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

Copy `.env.example` to `.env`:

```powershell
Copy-Item .env.example .env
```

## Choose the LLM

### Ollama (default)
Install and start Ollama, then:

```powershell
ollama pull qwen2.5:3b
```

Keep `LLM_PROVIDER=ollama` in `.env`.

### OpenAI
Set `LLM_PROVIDER=openai` and set `OPENAI_API_KEY` in `.env`.

## Run

1. Put PDF files in `documents/`.
2. Index them (run again whenever source PDFs change):

```powershell
python ingest.py
```

3. Start chat:

```powershell
python chat.py
```

Or use a named conversation thread:

```powershell
python chat.py --session-id employee-001
```

## Memory and storage
- Qdrant vectors are stored persistently in `qdrant_db/`.
- Conversation history is managed by LangGraph `InMemorySaver` in RAM.
- The same `--session-id` continues the same thread during one running process.
- The conversation history is cleared when `chat.py` exits.
- If you change the embedding model, rerun `python ingest.py` so the vector dimension and embeddings match.

## Re-indexing behavior
`ingest.py` deletes and recreates only the configured Qdrant collection before adding the current PDFs. Do not run ingestion while `chat.py` is still using the local Qdrant database. Stop chat first.

## PDF limitation
The sample uses text extraction. Scanned/image-only PDFs need OCR before ingestion. The included HR document is fictional demo content, not an official company policy.
