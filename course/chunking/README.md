# Chunking

How documents are split before embedding and retrieval.

## Examples

| Folder | What it does |
|---|---|
| `01-fixed-size` | Split `sample_document.txt` every 200 characters |
| `02-fixed-size-with-overlap` | Same split with a 50-character overlap |
| `03-structure-based-headings` | Split `software_architecture.txt` on numbered headings and write `chunks.json` |
| `04-rag-page-and-overlap-chunking` | RAG indexer: page extraction + overlapping sentence-aware chunks |
| `05-rag-section-aware-chunking` | RAG indexer: HR section / subsection chunks with search labels |
| `06-langchain-recursive-text-splitter` | LangChain `RecursiveCharacterTextSplitter` used by the Qdrant RAG app |

Run a simple example from inside its folder so the sample `.txt` file is found:

```bash
cd 01-fixed-size
python 1_fixed_size.py
```

Related: [`../rag/`](../rag/).
