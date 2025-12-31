import json
import os
import chromadb
from sentence_transformers import SentenceTransformer

# ----------------------------
# Paths
# ----------------------------
CHUNKS_FILE = "data/chunks/chunks.json"
VECTORSTORE_DIR = "vectorstore"

# ----------------------------
# Load local embedding model
# ----------------------------
print("🔧 Loading embedding model (all-MiniLM-L6-v2)...")
model = SentenceTransformer("all-MiniLM-L6-v2")

def embed_text(text):
    """Generate embeddings locally (no API required)."""
    return model.encode(text).tolist()

# ----------------------------
# Load chunks
# ----------------------------
def load_chunks():
    with open(CHUNKS_FILE, "r", encoding="utf-8") as f:
        return json.load(f)

# ----------------------------
# Main process
# ----------------------------
def main():
    # Ensure vectorstore folder exists
    os.makedirs(VECTORSTORE_DIR, exist_ok=True)

    # Initialize Chroma client (new API)
    print("📦 Initializing Chroma vector store...")
    chroma_client = chromadb.PersistentClient(path=VECTORSTORE_DIR)

    # Create or load collection
    collection = chroma_client.get_or_create_collection(
        name="annual_reports",
        metadata={"hnsw:space": "cosine"},
        embedding_function=None  # We handle embeddings manually
    )

    chunks = load_chunks()
    print(f"📄 Loaded {len(chunks)} chunks. Generating embeddings...")

    for chunk in chunks:
     chunk_id = chunk["id"]
     text = chunk["text"]

     embedding = embed_text(text)

     # Chroma does NOT accept None in metadata
     page_value = chunk["page"] if chunk["page"] is not None else "No Page number in html"

     collection.add(
        ids=[chunk_id],
        documents=[text],
        metadatas=[{
            "company": chunk["company"],
            "document": chunk["document"],
            "page": page_value,
            "chunk_index": chunk["chunk_index"]
        }],
        embeddings=[embedding]
      )

    print("✨ Vector store built successfully!")
    print(f"📁 Saved at: {VECTORSTORE_DIR}")

# ----------------------------
# Run
# ----------------------------
if __name__ == "__main__":
    main()
