# RAG

Retrieval-augmented generation examples from the course. Use this folder when you want working RAG code.

## Projects

### 01-basic-chroma-hr-rag
First HR policy RAG app.
- `index.py` — read `data/HR_Policy.docx`, chunk pages with overlap, embed with OpenAI, store in Chroma
- `app.py` — embed the question, retrieve top chunks, answer with page citations
- `docs.docx`, `diagram.png` — lecture notes and architecture diagram

```bash
cd 01-basic-chroma-hr-rag
pip install -r requirements.txt openai
python index.py
python app.py
```

### 02-hybrid-retrieval-hr-rag
Stronger retriever over the same HR handbook.
- `index.py` — section-aware chunking plus search labels / terms in metadata
- `app.py` — semantic search, BM25 keyword search, metadata search, Reciprocal Rank Fusion

```bash
cd 02-hybrid-retrieval-hr-rag
pip install chromadb python-docx openai
python index.py
python app.py
```

### 03-embedding-and-similarity-basics
How retrieval ranking works before a full RAG app:
- MiniLM embeddings
- cosine similarity
- PCA plot of query vs chunks

### 04-chunking-for-rag
Chunking methods that feed RAG indexing: fixed size, overlap, structure-based headings.

### 05-langchain-qdrant-rag
LangChain conversational RAG:
- `ingest.py` — PDF → chunks → OpenAI embeddings → local Qdrant
- `chat.py` — retrieve, keep short conversation memory, answer with sources

```bash
cd 05-langchain-qdrant-rag
pip install -r requirements.txt
python ingest.py
python chat.py
```

Related folders: [`../chunking/`](../chunking/), [`../embedding/`](../embedding/), [`../langchain/`](../langchain/).
