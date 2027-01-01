import math
import os
import re
from collections import Counter, defaultdict
from pathlib import Path

import chromadb
from openai import OpenAI

BASE_PATH = Path(__file__).resolve().parent
VECTOR_DB_PATH = BASE_PATH / "chroma_db"
COLLECTION_NAME = "hr_policy_handbook"

EMBEDDING_MODEL = "text-embedding-3-small"
CHAT_MODEL = os.getenv("OPENAI_MODEL", "gpt-5-mini")

# Candidate count used by each retrieval method before final ranking.
CANDIDATE_MULTIPLIER = 4
RRF_K = 60

client = OpenAI()
chroma = chromadb.PersistentClient(path=str(VECTOR_DB_PATH))

# ---------------------------------------------------------------------------
# Text utilities
# ---------------------------------------------------------------------------
def tokenize(text):
    """Tokenize English, numbers, and Bangla text."""
    return re.findall(r"[a-z0-9]+|[\u0980-\u09FF]+", str(text).lower())

def split_metadata_values(value):
    """Convert scalar metadata strings such as 'leave; attendance' to a list."""
    if value is None:
        return []
    if isinstance(value, (list, tuple)):
        return [str(item).strip() for item in value if str(item).strip()]
    return [
        item.strip()
        for item in re.split(r"[|,;]", str(value))
        if item.strip()
    ]

def metadata_text(metadata):
    """Combine searchable metadata fields into one string."""
    fields = (
        "section_id",
        "section_title",
        "subsection_id",
        "subsection_title",
        "section_labels",
        "search_labels",
        "search_terms",
    )
    return " ".join(str(metadata.get(field, "")) for field in fields).lower()

def get_page(metadata):
    """Support both the old indexer's 'page' and enriched indexer's 'source_page'."""
    return metadata.get("source_page", metadata.get("page", "unknown"))

# ---------------------------------------------------------------------------
# BM25 implementation
# ---------------------------------------------------------------------------

class BM25Index:
    """Small, dependency-free BM25 index suitable for this HR handbook demo."""
    def __init__(self, documents, k1=1.5, b=0.75):
        self.documents = documents
        self.k1 = k1
        self.b = b
        self.tokenized = [tokenize(doc) for doc in documents]
        self.doc_lengths = [len(tokens) for tokens in self.tokenized]
        self.avgdl = (
            sum(self.doc_lengths) / len(self.doc_lengths)
            if self.doc_lengths else 0.0
        )

        self.doc_freq = Counter()
        self.term_freqs = []
        for tokens in self.tokenized:
            frequencies = Counter(tokens)
            self.term_freqs.append(frequencies)
            self.doc_freq.update(set(tokens))

        self.n_docs = len(documents)
        self.idf = {
            term: math.log(
                1 + (self.n_docs - frequency + 0.5) / (frequency + 0.5)
            )
            for term, frequency in self.doc_freq.items()
        }

    def get_scores(self, query):
        query_terms = tokenize(query)
        scores = [0.0] * self.n_docs

        if not self.n_docs or not self.avgdl:
            return scores

        for term in query_terms:
            term_idf = self.idf.get(term)
            if term_idf is None:
                continue

            for index, frequencies in enumerate(self.term_freqs):
                tf = frequencies.get(term, 0)
                if not tf:
                    continue

                doc_length = self.doc_lengths[index]
                denominator = tf + self.k1 * (
                    1 - self.b + self.b * doc_length / self.avgdl
                )
                scores[index] += (
                    term_idf * tf * (self.k1 + 1) / denominator
                )

        return scores


# ---------------------------------------------------------------------------
# Load Chroma collection and build the local BM25 index
# ---------------------------------------------------------------------------

def load_collection():
    try:
        collection = chroma.get_collection(name=COLLECTION_NAME)
    except Exception as exc:
        raise RuntimeError(
            f"Chroma collection '{COLLECTION_NAME}' was not found. "
            "Run your indexing script first."
        ) from exc

    if collection.count() == 0:
        raise RuntimeError(
            "Chroma collection is empty. Run the indexing script first."
        )

    stored = collection.get(
        include=["documents", "metadatas"]
    )

    records = []
    for index, chunk_id in enumerate(stored["ids"]):
        document = stored["documents"][index]
        metadata = (stored.get("metadatas") or [])[index] or {}
        records.append({
            "id": chunk_id,
            "text": document,
            "metadata": metadata,
        })

    return collection, records
collection, records = load_collection()
bm25_index = BM25Index([record["text"] for record in records])

print(f"Loaded Chroma collection: {COLLECTION_NAME}")
print(f"Indexed chunks available: {len(records)}")

ENRICHED_METADATA_FIELDS = {
    "section_id",
    "subsection_id",
    "search_labels",
    "search_terms",
}
has_enriched_metadata = any(
    ENRICHED_METADATA_FIELDS.intersection(record["metadata"].keys())
    for record in records
)

if not has_enriched_metadata:
    print(
        "WARNING: Enriched section/subsection/label metadata was not found. "
        "Semantic and BM25 retrieval will work, but metadata retrieval "
        "requires re-indexing with the enriched indexer."
    )


# ---------------------------------------------------------------------------
# 1. Semantic search (embedding + Chroma cosine similarity)
# ---------------------------------------------------------------------------

def semantic_search(question, candidate_k=12):
    query_embedding = client.embeddings.create(
        model=EMBEDDING_MODEL,
        input=question,
    ).data[0].embedding

    result = collection.query(
        query_embeddings=[query_embedding],
        n_results=min(candidate_k, collection.count()),
        include=["documents", "metadatas", "distances"],
    )

    hits = []
    ids = result.get("ids", [[]])[0]
    documents = result.get("documents", [[]])[0]
    metadatas = result.get("metadatas", [[]])[0]
    distances = result.get("distances", [[]])[0]

    for index, chunk_id in enumerate(ids):
        hits.append({
            "id": chunk_id,
            "text": documents[index],
            "metadata": metadatas[index] or {},
            "semantic_distance": distances[index],
            "retrieval_method": "semantic",
        })

    return hits

# ---------------------------------------------------------------------------
# 2. Keyword search (BM25)
# ---------------------------------------------------------------------------
def keyword_search(question, candidate_k=12):
    scores = bm25_index.get_scores(question)
    ranked_indices = sorted(
        range(len(scores)),
        key=lambda index: scores[index],
        reverse=True,
    )

    hits = []
    for index in ranked_indices:
        if scores[index] <= 0:
            continue

        record = records[index]
        hits.append({
            **record,
            "bm25_score": scores[index],
            "retrieval_method": "keyword",
        })

        if len(hits) >= candidate_k:
            break
    return hits
# ---------------------------------------------------------------------------
# 3. Metadata search (section ID, subsection ID, labels, search terms)
# ---------------------------------------------------------------------------
def metadata_search(question, candidate_k=12):
    query = question.lower()
    query_tokens = set(tokenize(question))

    requested_ids = set(
        match.upper()
        for match in re.findall(r"\bHR-\d{2}(?:\.\d{2})?\b", question, re.I)
    )

    ranked = []

    for record in records:
        metadata = record["metadata"]
        score = 0.0
        matched_reasons = []

        section_id = str(metadata.get("section_id", "")).upper()
        subsection_id = str(metadata.get("subsection_id", "")).upper()

        if subsection_id and subsection_id in requested_ids:
            score += 100
            matched_reasons.append(f"subsection_id={subsection_id}")

        if section_id and section_id in requested_ids:
            score += 80
            matched_reasons.append(f"section_id={section_id}")

        # Compare query words with labels and search terms supplied at indexing time.
        label_values = (
            split_metadata_values(metadata.get("section_labels"))
            + split_metadata_values(metadata.get("search_labels"))
        )
        term_values = split_metadata_values(metadata.get("search_terms"))

        for label in label_values:
            label_lower = label.lower()
            label_tokens = set(tokenize(label))
            if label_lower and label_lower in query:
                score += 12
                matched_reasons.append(f"label='{label}'")
            elif label_tokens and label_tokens.issubset(query_tokens):
                score += 8
                matched_reasons.append(f"label='{label}'")

        for term in term_values:
            term_lower = term.lower()
            term_tokens = set(tokenize(term))
            if term_lower and term_lower in query:
                score += 8
                matched_reasons.append(f"term='{term}'")
            elif term_tokens and term_tokens.issubset(query_tokens):
                score += 5
                matched_reasons.append(f"term='{term}'")

        # Support boolean label_<name> metadata flags if the indexer created them.
        for key, value in metadata.items():
            if key.startswith("label_") and value is True:
                label = key[len("label_"):].replace("_", " ")
                if label in query or set(tokenize(label)).issubset(query_tokens):
                    score += 10
                    matched_reasons.append(f"{key}=true")

        if score > 0:
            ranked.append((score, record, matched_reasons))

    ranked.sort(key=lambda item: item[0], reverse=True)

    return [
        {
            **record,
            "metadata_score": score,
            "metadata_matches": reasons,
            "retrieval_method": "metadata",
        }
        for score, record, reasons in ranked[:candidate_k]
    ]


# ---------------------------------------------------------------------------
# 4. Hybrid retrieval (Reciprocal Rank Fusion)
# ---------------------------------------------------------------------------

def hybrid_search(question, candidate_k=12, top_k=4):
    semantic_hits = semantic_search(question, candidate_k)
    keyword_hits = keyword_search(question, candidate_k)
    metadata_hits = metadata_search(question, candidate_k)

    # RRF combines rankings from different retrieval methods without requiring
    # their raw scores to have the same scale.
    fused = {}

    for result_list in (semantic_hits, keyword_hits, metadata_hits):
        for rank, hit in enumerate(result_list, start=1):
            chunk_id = hit["id"]

            if chunk_id not in fused:
                fused[chunk_id] = {
                    **hit,
                    "rrf_score": 0.0,
                    "retrieval_methods": [],
                }

            fused[chunk_id]["rrf_score"] += 1.0 / (RRF_K + rank)

            method = hit["retrieval_method"]
            if method not in fused[chunk_id]["retrieval_methods"]:
                fused[chunk_id]["retrieval_methods"].append(method)

            # Preserve method-specific diagnostic scores.
            for score_key in (
                "semantic_distance",
                "bm25_score",
                "metadata_score",
                "metadata_matches",
            ):
                if score_key in hit:
                    fused[chunk_id][score_key] = hit[score_key]

    ranked = sorted(
        fused.values(),
        key=lambda hit: hit["rrf_score"],
        reverse=True,
    )

    return ranked[:top_k]


# ---------------------------------------------------------------------------
# Retrieval dispatcher
# ---------------------------------------------------------------------------

def retrieve(question, mode="hybrid", top_k=4):
    candidate_k = max(top_k * CANDIDATE_MULTIPLIER, 12)
    if mode == "semantic":
        return semantic_search(question, candidate_k)[:top_k]
    if mode == "keyword":
        return keyword_search(question, candidate_k)[:top_k]

    if mode == "metadata":
        return metadata_search(question, candidate_k)[:top_k]

    if mode == "hybrid":
        return hybrid_search(question, candidate_k, top_k)

    raise ValueError(
        "Invalid mode. Choose: semantic, keyword, metadata, or hybrid."
    )

# ---------------------------------------------------------------------------
# LLM answer generation
# ---------------------------------------------------------------------------
def format_source(hit):
    metadata = hit.get("metadata", {})
    page = get_page(metadata)
    section_id = metadata.get("section_id")
    subsection_id = metadata.get("subsection_id")
    section_title = metadata.get("section_title")
    subsection_title = metadata.get("subsection_title")

    details = [f"HR Policy page {page}"]

    if section_id:
        details.append(str(section_id))
    if section_title:
        details.append(str(section_title))
    if subsection_id:
        details.append(str(subsection_id))
    if subsection_title:
        details.append(str(subsection_title))

    return " | ".join(details)


def ask(question, mode="hybrid", top_k=4):
    hits = retrieve(question, mode=mode, top_k=top_k)

    print("\n" + "=" * 78)
    print(f"RETRIEVED CHUNKS | MODE: {mode.upper()}")
    print("=" * 78)

    if not hits:
        print("No relevant chunks were found.")
        return

    context_parts = []

    for index, hit in enumerate(hits, start=1):
        source = format_source(hit)
        print(f"\n[Chunk {index} | {source}]")
        if "rrf_score" in hit:
            print(
                f"RRF score: {hit['rrf_score']:.5f} | "
                f"Methods: {', '.join(hit.get('retrieval_methods', []))}"
            )
        if "semantic_distance" in hit:
            print(f"Cosine distance: {hit['semantic_distance']:.4f}")
        if "bm25_score" in hit:
            print(f"BM25 score: {hit['bm25_score']:.4f}")
        if "metadata_score" in hit:
            print(f"Metadata score: {hit['metadata_score']:.2f}")

        print(hit["text"])
        context_parts.append(
            f"[Source: {source}]\n{hit['text']}"
        )

    context = "\n\n".join(context_parts)

    response = client.responses.create(
        model=CHAT_MODEL,
        instructions=(
            "You are a friendly HR policy assistant. Answer using only the retrieved "
            "excerpts. Do not invent or assume policy rules. If the excerpts "
            "do not contain enough information, say so clearly. Cite the "
            "relevant source using the page and section information supplied "
            "in the context, for example [HR Policy, page 12, HR-11]. "
            "If retrieved excerpts conflict or are incomplete, explain that."
        ),
        input=(
            f"Retrieved excerpts:\n{context}\n\n"
            f"Employee question: {question}\n\n"
            "Answer clearly and cite the relevant source page(s) and section(s)."
        ),
    )

    print("\n" + "=" * 78)
    print("LLM RESPONSE")
    print("=" * 78)
    print(response.output_text)

def main():
    print("\nHR Policy RAG Assistant")
    print("Retrieval modes: semantic | keyword | metadata | hybrid")
    print("Press Enter to use hybrid retrieval.")
    print("Type 'exit' to quit.\n")

    while True:
        question = input("Ask your HR policy question: ").strip()

        if question.lower() in {"exit", "quit"}:
            print("Goodbye.")
            break

        if not question:
            print("Please enter a question.")
            continue

        mode = input(
            "Retrieval mode [semantic/keyword/metadata/hybrid] (hybrid): "
        ).strip().lower() or "hybrid"

        if mode not in {"semantic", "keyword", "metadata", "hybrid"}:
            print("Invalid mode. Using hybrid.")
            mode = "hybrid"

        try:
            ask(question, mode=mode, top_k=4)
        except Exception as exc:
            print(f"\nError: {exc}")

if __name__ == "__main__":
    main()
