import os
from typing import List, Dict, Any

import requests
import chromadb
from sentence_transformers import SentenceTransformer
from dotenv import load_dotenv

# -----------------------------
# CONFIG
# -----------------------------
#print("conversation started")
conversation_history = []

BASE_DIR = os.path.dirname(__file__)
VECTORSTORE_DIR = os.path.join(BASE_DIR, "vectorstore")
COLLECTION_NAME = "annual_reports"

load_dotenv()
GROQ_API_KEY = os.getenv("GROQ_API_KEY")

if not GROQ_API_KEY:
    raise RuntimeError("GROQ_API_KEY not set in .env")

# Groq API
GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"
GROQ_MODEL = "llama-3.1-8b-instant"  # fast, good for RAG

# -----------------------------
# EMBEDDING MODEL (LOCAL)
# -----------------------------
embedder = SentenceTransformer("all-MiniLM-L6-v2")

# -----------------------------
# LOAD CHROMA DB
# -----------------------------
client = chromadb.PersistentClient(path=VECTORSTORE_DIR)
collection = client.get_collection(COLLECTION_NAME)


# -----------------------------
# RETRIEVAL
# -----------------------------
def retrieve_chunks(question: str, k: int = 5) -> List[Dict[str, Any]]:
    q_emb = embedder.encode(question).tolist()

    result = collection.query(
        query_embeddings=[q_emb],
        n_results=k,
        include=["documents", "metadatas"],
    )

    docs = result["documents"][0]
    metas = result["metadatas"][0]
    ids = result["ids"][0]

    chunks = []
    for cid, text, meta in zip(ids, docs, metas):
        chunks.append({"id": cid, "text": text, "metadata": meta})
    return chunks


def format_context(chunks: List[Dict[str, Any]]) -> str:
    parts = []
    for i, ch in enumerate(chunks, 1):
        meta = ch["metadata"]
        doc = meta.get("document", "Unknown")
        page = meta.get("page", "N/A")
        parts.append(f"[Source {i}: {doc} | page {page}]\n{ch['text']}\n")
    return "\n\n".join(parts)


# -----------------------------
# FOLLOW-UP QUESTION LOGIC
# -----------------------------
def is_followup(q: str) -> bool:
    f = q.lower().strip()
    phrases = [
        "what about", "and", "why",
        "could not", "couldn't", "same for",
        "what about last year", "what do you mean",
        "follow", "more", "explain"
    ]
    return any(p in f for p in phrases)


def get_last_main_question() -> str:
    for msg in reversed(conversation_history):
        if msg["role"] == "user" and not is_followup(msg["content"]):
            return msg["content"]
    return None


# -----------------------------
# SYSTEM PROMPT (UNCHANGED)
# -----------------------------
system_prompt = """
You are a financial and corporate analysis assistant.
Take your time and read the documents carefully.
You MUST answer ONLY for the asked question.
Provide answers with exact numbers and units as in the documents.
You MUST understand follow-up questions.
""".strip()


# -----------------------------
# CALL GROQ API
# -----------------------------
def call_groq(full_context: str) -> str:
    headers = {
        "Authorization": f"Bearer {GROQ_API_KEY}",
        "Content-Type": "application/json",
    }

    payload = {
        "model": GROQ_MODEL,
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": full_context},
        ],
        "temperature": 0.1,
    }

    resp = requests.post(GROQ_API_URL, json=payload, headers=headers, timeout=200)
    resp.raise_for_status()
    data = resp.json()

    return data["choices"][0]["message"]["content"]


# -----------------------------
# MAIN RAG PIPELINE
# -----------------------------
def answer_question(question: str, k: int = 5) -> Dict[str, Any]:
    conversation_history.append({"role": "user", "content": question})

    # choose correct retrieval target
    if is_followup(question):
        retrieval_question = get_last_main_question() or question
    else:
        retrieval_question = question

    chunks = retrieve_chunks(retrieval_question, k=k)
    rag_context = format_context(chunks)

    # Inject conversation history
    past_chat = "\n".join(
        f"{m['role'].upper()}: {m['content']}"
        for m in conversation_history[-10:]
    )

    full_context = f"""
CONVERSATION SO FAR:
{past_chat}

QUESTION:
{question}

RAG CONTEXT:
{rag_context}
""".strip()

    answer = call_groq(full_context)

    conversation_history.append({"role": "assistant", "content": answer})

    return {"answer": answer, "sources": chunks}


# -----------------------------
# RUN
# -----------------------------
if __name__ == "__main__":
    q = input("Ask a question: ")
    result = answer_question(q)

    print("\nANSWER:\n", result["answer"])
    print("\nSOURCES:")
    for src in result["sources"]:
        meta = src["metadata"]
        print(f" - {meta['document']} | page {meta['page']}")

