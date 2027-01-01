# pip install sentence-transformers numpy
from sentence_transformers import SentenceTransformer

# Step 1: Load embedding model
model = SentenceTransformer(
    "sentence-transformers/all-MiniLM-L6-v2", token=False
) # all-MiniLM-L6-v2 → 384 dimensions

# Step 2: Our document chunks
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

# Step 3: Generate embeddings
embeddings = model.encode(chunks)

# Step 4: Display embeddings
for index, embedding in enumerate(embeddings):
    print(f"\nChunk {index + 1}")
    print("Vector:", embedding)
    print("Dimensions:", len(embedding))
