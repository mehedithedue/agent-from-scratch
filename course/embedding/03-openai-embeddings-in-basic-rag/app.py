import argparse
import os
from pathlib import Path
import chromadb
from openai import OpenAI

base_path = Path(__file__).resolve().parent
vector_DB_path = base_path / "chroma_db"
hr_policy_collection = "hr_policy_handbook"
embed_model = "text-embedding-3-small"
conversation_model = os.getenv("OPENAI_MODEL", "gpt-5-mini")
openai_client = OpenAI()
chroma = chromadb.PersistentClient(path=str(vector_DB_path))

def retrieve(question, top_k=4):
    collection = chroma.get_or_create_collection(
        name=hr_policy_collection, metadata={"hnsw:space": "cosine"}
    )
    if collection.count() == 0:
        raise RuntimeError("Vector DB is empty. First run: python app.py index")
    embedding = openai_client.embeddings.create(
        model=embed_model, input=question
    ).data[0].embedding
    result = collection.query(
        query_embeddings=[embedding],
        n_results=min(top_k, collection.count()),
        include=["documents", "metadatas", "distances"],
    )
    return [
        {"text": text,
         "page": result["metadatas"][0][i]["page"],
         "distance": result["distances"][0][i]}
        for i, text in enumerate(result["documents"][0])
    ]

def ask(question, top_k=4):
    hits = retrieve(question, top_k)
    print("\n" + "=" * 68 + "\nRETRIEVED CHUNKS FROM CHROMADB\n" + "=" * 68)
    for i, hit in enumerate(hits, 1):
        print(f"\n[Chunk {i} | HR Policy page {hit['page']} | distance={hit['distance']:.4f}]")
        print(hit["text"])
    context = "\n\n".join(
        f"[Source: HR Policy page {h['page']}]\n{h['text']}" for h in hits
    )
    response = openai_client.responses.create(
        model=conversation_model,
        instructions=(
            "You are an HR policy assistant. Answer using only the retrieved "
            "excerpts. Do not invent rules. If they do not answer the question, "
            "say that you do not have enough information. Cite pages "
            "like [HR Policy, page 12]."
        ),
        input=f"Retrieved excerpts:\n{context}\n\nEmployee question: {question}\n"
              "Answer clearly and cite relevant page number(s).",
    )
    print("\n" + "=" * 68 + "\nLLM RESPONSE\n" + "=" * 68)
    print(response.output_text)

def main():
    question = input("Hi, I am your HR assistant. Ask me your question: ").strip()
    if question:
        ask(question)
    else:
        print("No question entered.")

if __name__ == "__main__":
    main()
