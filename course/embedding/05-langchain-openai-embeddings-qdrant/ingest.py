import os
from pathlib import Path
from uuid import uuid4
from dotenv import load_dotenv
from pypdf import PdfReader
from qdrant_client import QdrantClient, models
from langchain_core.documents import Document
from langchain_openai import OpenAIEmbeddings
from langchain_qdrant import QdrantVectorStore
from langchain_text_splitters import RecursiveCharacterTextSplitter

load_dotenv()
DOCUMENT_DIR = Path("documents")
QDRANT_PATH = os.getenv("QDRANT_PATH", "./qdrant_db")
COLLECTION_NAME = os.getenv("QDRANT_COLLECTION", "hr_policy")

EMBEDDING_MODEL = os.getenv(
    "OPENAI_EMBEDDING_MODEL",
    "text-embedding-3-small"
)

CHUNK_SIZE = int(os.getenv("CHUNK_SIZE", "1000"))
CHUNK_OVERLAP = int(os.getenv("CHUNK_OVERLAP", "200"))

def create_embeddings():
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    if not api_key or api_key == "replace-with-your-openai-api-key":
        raise RuntimeError(
            "Please configure OPENAI_API_KEY in .env"
        )

    return OpenAIEmbeddings(
        model=EMBEDDING_MODEL,
        api_key=api_key
    )

def load_pdf_documents():
    pdf_files = sorted(DOCUMENT_DIR.glob("*.pdf"))
    if not pdf_files:
        raise FileNotFoundError(
            f"No PDF files found in {DOCUMENT_DIR.resolve()}"
        )
    documents = []
    skipped_pages = 0
    for pdf_path in pdf_files:
        print(f"[PDF] Reading: {pdf_path.name}")
        reader = PdfReader(str(pdf_path))
        if reader.is_encrypted:
            try:
                decrypted = reader.decrypt("")
            except Exception as exc:
                raise ValueError(
                    f"Could not decrypt {pdf_path.name}"
                ) from exc

            if not decrypted:
                raise ValueError(
                    f"Password-protected PDF: {pdf_path.name}"
                )

        for page_index, page in enumerate(reader.pages):
            text = (page.extract_text() or "").strip()
            if not text:
                skipped_pages += 1
                continue
            document = Document(
                page_content=text,
                metadata={
                    "source": pdf_path.name,
                    "page": page_index
                }
            )
            documents.append(document)
    if not documents:
        raise ValueError(
            "No extractable PDF text found. "
            "Scanned PDFs require OCR."
        )
    if skipped_pages:
        print(f"[WARNING] Skipped {skipped_pages} empty pages.")
    return documents

def split_documents(documents):
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
        add_start_index=True
    )
    chunks = splitter.split_documents(documents)
    if not chunks:
        raise ValueError("No chunks were generated.")
    print(f"[CHUNKING] Created {len(chunks)} chunks.")
    return chunks

def store_documents(chunks):
    Path(QDRANT_PATH).mkdir(
        parents=True,
        exist_ok=True
    )
    embeddings = create_embeddings()
    print("[EMBEDDING] Checking vector dimensions...")
    vector_size = len(
        embeddings.embed_query("RAG vector dimension check")
    )
    client = QdrantClient(path=QDRANT_PATH)

    try:
        if client.collection_exists(COLLECTION_NAME):
            print("[QDRANT] Recreating existing collection.")
            client.delete_collection(COLLECTION_NAME)
        client.create_collection(
            collection_name=COLLECTION_NAME,
            vectors_config=models.VectorParams(
                size=vector_size,
                distance=models.Distance.COSINE
            )
        )

        vector_store = QdrantVectorStore(
            client=client,
            collection_name=COLLECTION_NAME,
            embedding=embeddings
        )
        ids = [str(uuid4()) for _ in chunks]
        vector_store.add_documents(
            documents=chunks,
            ids=ids
        )
    finally:
        client.close()
    print(f"[QDRANT] Indexed {len(chunks)} chunks.")
def main():
    print("\n=== LANGCHAIN RAG INGESTION ===\n")
    documents = load_pdf_documents()
    print(f"[LOAD] Loaded {len(documents)} pages.")
    chunks = split_documents(documents)
    store_documents(chunks)
    print("\n[COMPLETE] Ingestion successful!")
    print(f"Collection: {COLLECTION_NAME}")
    print(f"Database: {Path(QDRANT_PATH).resolve()}")

if __name__ == "__main__":
    main()
