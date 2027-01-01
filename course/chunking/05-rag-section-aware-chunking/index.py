import argparse
import re
from pathlib import Path
from typing import Dict, List, Optional
import chromadb
from docx import Document
from openai import OpenAI

BASE_DIR = Path(__file__).resolve().parent
DEFAULT_INPUT = BASE_DIR / "data" / "HR_Policy.docx"
DEFAULT_DB = BASE_DIR / "chroma_db"
DEFAULT_COLLECTION = "hr_policy_handbook"
DEFAULT_EMBED_MODEL = "text-embedding-3-small"

SECTION_HEADING_RE = re.compile(r"^(HR-\d{2})\s*\|\s*(.+)$")
SUBSECTION_HEADING_RE = re.compile(r"^(HR-\d{2}\.\d{2})\s*\|\s*(.+)$")
ID_RE = re.compile(r"^(?:HR-\d{2}|HR-\d{2}\.\d{2})$")

def split_csv_metadata(value: str) -> List[str]:
    """Convert comma/semicolon-separated labels into normalized values."""
    if not value:
        return []
    return [
        item.strip().lower()
        for item in re.split(r"[,;]", value)
        if item.strip()
    ]

def split_into_chunks(
    text: str,
    chunk_size: int = 1200,
    overlap: int = 150,
) -> List[str]:
    """Split one subsection body into overlapping, sentence-aware chunks."""
    text = re.sub(r"\s+", " ", text).strip()
    if not text:
        return []

    if chunk_size <= 0:
        raise ValueError("chunk_size must be greater than zero.")
    if overlap < 0 or overlap >= chunk_size:
        raise ValueError("overlap must be >= 0 and smaller than chunk_size.")

    chunks = []
    start = 0

    while start < len(text):
        end = min(start + chunk_size, len(text))

        if end < len(text):
            # Prefer a sentence boundary in the latter 40% of the candidate.
            boundary = max(
                text.rfind(". ", start + int(chunk_size * 0.60), end),
                text.rfind("? ", start + int(chunk_size * 0.60), end),
                text.rfind("! ", start + int(chunk_size * 0.60), end),
            )
            if boundary > start:
                end = boundary + 1
        chunk = text[start:end].strip()
        if chunk:
            chunks.append(chunk)
        if end >= len(text):
            break
        start = max(end - overlap, start + 1)
    return chunks

def extract_structured_subsections(docx_path: Path) -> List[Dict]:
    doc = Document(str(docx_path))
    records: List[Dict] = []

    current_section: Optional[Dict] = None
    current_subsection: Optional[Dict] = None
    current_field: Optional[str] = None

    def save_subsection():
        nonlocal current_subsection, current_section
        if current_section and current_subsection:
            body = "\n".join(current_subsection.pop("_body", [])).strip()
            current_subsection["text"] = body
            if body:
                record = {
                    **current_section,
                    **current_subsection,
                }
                records.append(record)
        current_subsection = None

    for paragraph in doc.paragraphs:
        raw = paragraph.text.strip()
        if not raw:
            continue

        style_name = paragraph.style.name if paragraph.style else ""
        if style_name == "Heading 1" and raw.lower().startswith("rag indexing notes"):
            save_subsection()
            break

        section_match = SECTION_HEADING_RE.match(raw)
        subsection_match = SUBSECTION_HEADING_RE.match(raw)

        if section_match:
            save_subsection()
            section_id, section_title = section_match.groups()
            current_section = {
                "section_id": section_id,
                "section_title": section_title.strip(),
                "section_labels": [],
                "source_page": int(section_id.split("-")[1]) + 1,
            }
            current_field = None
            continue

        if subsection_match:
            save_subsection()
            if not current_section:
                raise ValueError(
                    f"Found subsection heading before a section heading: {raw}"
                )
            subsection_id, subsection_title = subsection_match.groups()
            current_subsection = {
                "subsection_id": subsection_id,
                "subsection_title": subsection_title.strip(),
                "search_labels": [],
                "search_terms": [],
                "_body": [],
            }
            current_field = None
            continue

        if not current_section:
            # Cover/document-control content is not a policy subsection.
            continue

        if raw.startswith("SECTION_ID:"):
            continue

        if raw.startswith("SECTION_LABELS:"):
            current_section["section_labels"] = split_csv_metadata(
                raw.split(":", 1)[1]
            )
            continue

        if raw.startswith("SUBSECTION_ID:"):
            continue

        if raw.startswith("SEARCH_LABELS:"):
            if current_subsection:
                current_subsection["search_labels"] = split_csv_metadata(
                    raw.split(":", 1)[1]
                )
            continue

        if raw.startswith("SEARCH_TERMS:"):
            if current_subsection:
                current_subsection["search_terms"] = [
                    term.strip().lower()
                    for term in raw.split(":", 1)[1].split(";")
                    if term.strip()
                ]
            continue

        # Only body paragraphs beneath a recognized subsection are indexed.
        if current_subsection:
            current_subsection["_body"].append(raw)

    save_subsection()

    if not records:
        raise ValueError(
            "No structured HR subsections were found. "
            "Check that the input is the enriched HR Policy DOCX."
        )

    return records


def build_chunks(
    subsections: List[Dict],
    chunk_size: int,
    overlap: int,
) -> List[Dict]:
    chunks: List[Dict] = []

    for subsection in subsections:
        body_chunks = split_into_chunks(
            subsection["text"],
            chunk_size=chunk_size,
            overlap=overlap,
        )

        for chunk_number, body_chunk in enumerate(body_chunks, start=1):
            # Add the hierarchy to the embedded text so the chunk retains
            # context even when retrieved independently.
            embedding_text = (
                f"Section: {subsection['section_id']} - "
                f"{subsection['section_title']}\n"
                f"Subsection: {subsection['subsection_id']} - "
                f"{subsection['subsection_title']}\n"
                f"Topics: {', '.join(subsection['search_labels'])}\n"
                f"Content: {body_chunk}"
            )

            chunks.append({
                "id": (
                    f"{subsection['subsection_id']}-"
                    f"{chunk_number:03d}"
                ),
                "text": embedding_text,
                "body_text": body_chunk,
                "section_id": subsection["section_id"],
                "section_title": subsection["section_title"],
                "subsection_id": subsection["subsection_id"],
                "subsection_title": subsection["subsection_title"],
                "section_labels": subsection["section_labels"],
                "search_labels": subsection["search_labels"],
                "search_terms": subsection["search_terms"],
                "source_page": subsection["source_page"],
                "chunk_in_subsection": chunk_number,
            })

    return chunks


def to_chroma_metadata(chunk: Dict) -> Dict:
    """
    Chroma metadata values are scalar values. Store readable CSV strings
    and separate boolean flags to support exact label filters.
    """
    metadata = {
        "section_id": chunk["section_id"],
        "section_title": chunk["section_title"],
        "subsection_id": chunk["subsection_id"],
        "subsection_title": chunk["subsection_title"],
        "section_labels": ", ".join(chunk["section_labels"]),
        "search_labels": ", ".join(chunk["search_labels"]),
        "search_terms": "; ".join(chunk["search_terms"]),
        "source_page": int(chunk["source_page"]),
        "chunk_in_subsection": int(chunk["chunk_in_subsection"]),
    }

    # Example Chroma filter:
    # where={"label_attendance": True}
    for label in set(chunk["section_labels"] + chunk["search_labels"]):
        safe_label = re.sub(r"[^a-z0-9_]", "_", label.lower())
        if safe_label:
            metadata[f"label_{safe_label}"] = True

    return metadata


def index_policy(args):
    input_path = Path(args.input).expanduser().resolve()
    db_path = Path(args.db_path).expanduser().resolve()

    if not input_path.exists():
        raise FileNotFoundError(
            f"Cannot find enriched HR Policy document: {input_path}"
        )

    print(f"Reading document: {input_path}")
    subsections = extract_structured_subsections(input_path)
    chunks = build_chunks(
        subsections,
        chunk_size=args.chunk_size,
        overlap=args.overlap,
    )

    if not chunks:
        raise RuntimeError("No chunks were generated.")

    print(f"Sections indexed: {len(set(x['section_id'] for x in chunks))}")
    print(f"Subsections indexed: {len(subsections)}")
    print(f"Chunks generated: {len(chunks)}")

    client = chromadb.PersistentClient(path=str(db_path))

    # Rebuild the collection to prevent old chunk IDs or metadata remaining.
    try:
        client.delete_collection(name=args.collection)
        print(f"Deleted existing collection: {args.collection}")
    except Exception:
        pass

    collection = client.create_collection(
        name=args.collection,
        metadata={
            "hnsw:space": "cosine",
            "source_document": input_path.name,
            "embedding_model": args.embedding_model,
            "schema_version": "2",
        },
    )

    openai_client = OpenAI()
    batch_size = args.batch_size

    for start in range(0, len(chunks), batch_size):
        batch = chunks[start:start + batch_size]
        texts = [item["text"] for item in batch]

        response = openai_client.embeddings.create(
            model=args.embedding_model,
            input=texts,
        )

        # Keep vectors aligned with the original input order.
        vectors = [item.embedding for item in response.data]
        ids = [item["id"] for item in batch]
        metadatas = [to_chroma_metadata(item) for item in batch]

        collection.add(
            ids=ids,
            documents=texts,
            embeddings=vectors,
            metadatas=metadatas,
        )

        stored = min(start + len(batch), len(chunks))
        print(f"Stored {stored}/{len(chunks)} chunks")

    print("\nIndexing completed successfully.")
    print(f"ChromaDB directory : {db_path}")
    print(f"Collection         : {args.collection}")
    print(f"Stored vectors     : {collection.count()}")
    print("\nExample metadata filters:")
    print('  where={"section_id": "HR-06"}')
    print('  where={"subsection_id": "HR-06.02"}')
    print('  where={"label_attendance": True}')


def parse_args():
    parser = argparse.ArgumentParser(
        description="Index the enriched HR Policy document into ChromaDB."
    )
    parser.add_argument(
        "--input",
        default=str(DEFAULT_INPUT),
        help="Path to HR_Policy_RAG_Enriched.docx",
    )
    parser.add_argument(
        "--db-path",
        default=str(DEFAULT_DB),
        help="Persistent ChromaDB directory.",
    )
    parser.add_argument(
        "--collection",
        default=DEFAULT_COLLECTION,
        help="ChromaDB collection name.",
    )
    parser.add_argument(
        "--embedding-model",
        default=DEFAULT_EMBED_MODEL,
        help="OpenAI embedding model.",
    )
    parser.add_argument(
        "--chunk-size",
        type=int,
        default=1200,
        help="Maximum body text characters per chunk.",
    )
    parser.add_argument(
        "--overlap",
        type=int,
        default=150,
        help="Character overlap between chunks in the same subsection.",
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=64,
        help="Number of texts sent per embedding request.",
    )
    return parser.parse_args()


if __name__ == "__main__":
    index_policy(parse_args())
