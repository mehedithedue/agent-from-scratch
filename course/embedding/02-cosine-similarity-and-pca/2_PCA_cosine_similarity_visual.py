# Required packages:
# pip install sentence-transformers numpy scikit-learn matplotlib

from sentence_transformers import SentenceTransformer
from sklearn.decomposition import PCA
from sklearn.metrics.pairwise import cosine_similarity
import numpy as np
import matplotlib.pyplot as plt

model = SentenceTransformer(
    "sentence-transformers/all-MiniLM-L6-v2",
    token=False
)

chunks = [
    # Attendance & Working Hours
    "Employees must arrive at the office by 9 AM on working days.",
    "Employees are required to notify their manager when they are late.",
    "The standard working week consists of five working days.",

    # Leave & Holidays
    "Employees are entitled to 20 days of annual paid leave.",
    "Employees must submit sick leave requests with a medical certificate.",
    "Public holidays are observed according to the official government calendar.",

    # Remote Work
    "Employees may work remotely with prior approval from their manager.",
    "Remote employees must attend scheduled online team meetings.",
    "Employees working from home must remain available during office hours.",

    # Information Security
    "Employees must never share their account passwords with other people.",
    "Company data must be stored only in approved secure systems.",
    "Employees must report suspected security incidents immediately.",

    # Performance & Training
    "Employee performance is evaluated through an annual appraisal process.",
    "Managers should provide regular feedback to improve employee performance.",
    "The company provides professional training opportunities to its employees."
]

user_query = "How many annual leave days are employees entitled to?"

document_embeddings = model.encode(chunks)
query_embedding = model.encode([user_query])

print("\n========== EMBEDDING SHAPES ==========")
print("Document embeddings shape:", document_embeddings.shape)
print("Query embedding shape:", query_embedding.shape)
print("Embedding dimensions:", document_embeddings.shape[1])

# Combine the query and document vectors.
# PCA must receive them together so they share the same 2D coordinate system.
all_embeddings = np.vstack([document_embeddings, query_embedding])

print("Combined embeddings shape:", all_embeddings.shape)

# Result contains one similarity score for each document chunk.
cosine_similarity_scores = cosine_similarity(
    query_embedding,
    document_embeddings
)[0]

ranked_indices = np.argsort(cosine_similarity_scores)[::-1]

print("\n========== TOP 3 MATCHING CHUNKS ==========")
for rank, index in enumerate(ranked_indices[:3], start=1):
    print(
        f"{rank}. Chunk {index + 1} "
        f"(Cosine Similarity: {cosine_similarity_scores[index]:.4f})"
    )
    print(f"   {chunks[index]}")


pca = PCA(n_components=2)
reduced_embeddings = pca.fit_transform(all_embeddings)

# First 15 rows are document chunks; last row is the query.
reduced_chunks = reduced_embeddings[:-1]
reduced_query = reduced_embeddings[-1]

explained_variance = pca.explained_variance_ratio_
total_variance = np.sum(explained_variance)

plt.figure(figsize=(13, 9))

# Document chunks:
# Position = PCA coordinates
# Color = actual cosine similarity to the query
scatter = plt.scatter(
    reduced_chunks[:, 0],
    reduced_chunks[:, 1],
    c=cosine_similarity_scores,
    cmap="viridis",
    s=150,
    edgecolors="black",
    linewidths=0.6,
    zorder=2
)

colorbar = plt.colorbar(scatter)
colorbar.set_label("Cosine Similarity to User Query")

# User query is shown as a distinct red star.
plt.scatter(
    reduced_query[0],
    reduced_query[1],
    color="red",
    marker="*",
    s=450,
    edgecolors="black",
    linewidths=0.8,
    label="User Query",
    zorder=5
)

for index, coordinates in enumerate(reduced_chunks):
    # Show each chunk's actual cosine similarity beside its label.
    plt.annotate(
        f"Chunk {index + 1}  ({cosine_similarity_scores[index]:.3f})",
        (coordinates[0], coordinates[1]),
        xytext=(7, 7),
        textcoords="offset points",
        fontsize=8,
        bbox=dict(
            boxstyle="round,pad=0.2",
            facecolor="white",
            edgecolor="none",
            alpha=0.75
        )
    )

# Label the query.
plt.annotate(
    "USER QUERY",
    (reduced_query[0], reduced_query[1]),
    xytext=(-5, 18),
    textcoords="offset points",
    fontsize=9,
    fontweight="bold",
    color="red"
)

plt.xlabel("Principal Component 1 (PC1)")
plt.ylabel("Principal Component 2 (PC2)")
plt.title("User Query vs Document Chunks — PCA + Cosine Similarity")
plt.legend()
plt.grid(True, alpha=0.3)
plt.tight_layout()
plt.show()

print("\n========== TOP 3 MATCHING CHUNKS ==========")
for rank, index in enumerate(ranked_indices[:3], start=1):
    print(
        f"{rank}. Chunk {index + 1} "
        f"(Cosine Similarity: {cosine_similarity_scores[index]:.4f})"
    )
    print(f"   {chunks[index]}")
