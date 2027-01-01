# Embedding

Vector representations used for search and RAG.

## Files

### 01-sentence-transformer-vectors
`1_embedding_example.py` loads `all-MiniLM-L6-v2` and prints a 384-d vector for each HR policy sentence.

### 02-cosine-similarity-and-pca
`2_PCA_cosine_similarity_visual.py` embeds a leave-policy question, ranks chunks by cosine similarity, and plots PCA.

```bash
pip install -r requirements.txt
python 01-sentence-transformer-vectors/1_embedding_example.py
python 02-cosine-similarity-and-pca/2_PCA_cosine_similarity_visual.py
```

### 03-openai-embeddings-in-basic-rag
Copy of the first Chroma RAG app. `index.py` and `app.py` call OpenAI `text-embedding-3-small`.

### 04-openai-embeddings-in-hybrid-rag-index
Hybrid RAG indexer and query app. Semantic search embeds the question, then queries Chroma.

### 05-langchain-openai-embeddings-qdrant
LangChain `OpenAIEmbeddings` stored in Qdrant (`ingest.py` / `chat.py`).

Related: [`../rag/`](../rag/).
