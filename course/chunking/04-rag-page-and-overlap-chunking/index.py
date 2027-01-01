import os
from pickle import load
import re
from pathlib import Path
import chromadb
from docx import Document
from openai import OpenAI

openai_client = OpenAI()
base_path = Path(__file__).resolve().parent
hr_policy_file_path = base_path / "data" / "HR_Policy.docx"
vector_DB_path = base_path / "chroma_db"
hr_policy_collection = "hr_policy_handbook"
embed_model = "text-embedding-3-small"
chroma = chromadb.PersistentClient(path=str(vector_DB_path))

def extract_pages_from_hr_policy_docuement():
    doc = Document(hr_policy_file_path)
    pages, current_page, current_lines = [], 1, []
    for p in doc.paragraphs:
        text = p.text.strip()
        if not text:
            continue
        match = re.search(r"PAGE\s+(\d{2})\s+OF\s+20", text)
        if match:
            if current_lines:
                pages.append((current_page, " ".join(current_lines)))
                current_lines = []
            current_page = int(match.group(1))
        else:
            current_lines.append(text)
    if current_lines:
        pages.append((current_page, " ".join(current_lines)))
    return pages

def split_into_chunks(text, size=1000, overlap=150):
    text = re.sub(r"\s+", " ", text).strip()
    chunks, start = [], 0
    while start < len(text):
        end = min(start + size, len(text))
        if end < len(text):
            boundary = text.rfind(". ", start + int(size * 0.65), end)
            if boundary > start:
                end = boundary + 1
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= len(text):
            break
        start = max(end - overlap, start + 1)
    #print(chunks)
    return chunks

def index_policy():
    if not hr_policy_file_path.exists():
        raise FileNotFoundError(f"Cannot find HR policy document: {hr_policy_file_path}")
    chunks = []
    for page, text in extract_pages_from_hr_policy_docuement():
        for chunk_no, chunk in enumerate(split_into_chunks(text)):
            chunks.append({"text": chunk, "page": page, "page_chunk": chunk_no})
    try:
        chroma.delete_collection(hr_policy_collection)
    except Exception:
        pass
    collection = chroma.create_collection(
        name=hr_policy_collection, metadata={"hnsw:space": "cosine"}
    )
    print(f"Extracted pages: {len(extract_pages_from_hr_policy_docuement())}")
    print(f"Chunks created: {len(chunks)}")

    batch_size = 64
    for start in range(0, len(chunks), batch_size):
        batch = chunks[start:start + batch_size]
        texts = [x["text"] for x in batch]
        response = openai_client.embeddings.create(model=embed_model, input=texts)
        vectors = [item.embedding for item in response.data]
        ids = [f"hr-chunk-{start+i:04d}" for i in range(len(batch))]
        metadata = [{"page": x["page"], "chunk_index": start+i}
                    for i, x in enumerate(batch)]
        collection.add(ids=ids, documents=texts, embeddings=vectors, metadatas=metadata)
        print(f"Stored {min(start + batch_size, len(chunks))}/{len(chunks)} chunks")
    print(f"\nDone. ChromaDB path: {vector_DB_path}")
    print(f"Collection: {hr_policy_collection} | Stored vectors: {collection.count()}")

if __name__ == "__main__":
    index_policy()
