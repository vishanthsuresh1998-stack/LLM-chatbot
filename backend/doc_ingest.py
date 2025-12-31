import os
import io
from uuid import uuid4
from typing import List, Tuple

import pdfplumber
import chromadb
from fastapi import UploadFile
from sentence_transformers import SentenceTransformer


# paths
BASE_DIR = os.path.dirname(os.path.dirname(__file__))
DATA_DIR = os.path.join(BASE_DIR, "data", "pdfs")
VECTORSTORE = os.path.join(BASE_DIR, "vectorstore")

# embeddings + Chroma
EMBEDDER = SentenceTransformer("all-MiniLM-L6-v2")
client = chromadb.PersistentClient(path=VECTORSTORE)
#collection = client.get_collection("annual_reports")
#client = chromadb.PersistentClient(path=VECTORSTORE_DIR)

try:
    collection = client.get_collection("annual_reports")
except Exception:
    collection = client.create_collection(
        name="annual_reports",
        metadata={"hnsw:space": "cosine"}
    )

CHUNK_SIZE = 500
OVERLAP = 250


# ----------------------------
# Helpers
# ----------------------------

def chunk_text(text: str) -> List[str]:
    words = text.split()
    start = 0
    chunks = []
    while start < len(words):
        end = start + CHUNK_SIZE
        chunks.append(" ".join(words[start:end]))
        start += CHUNK_SIZE - OVERLAP
    return chunks


def extract_chunks(file_bytes: bytes) -> List[Tuple[str, int]]:
    """Return list of (chunk, page)."""
    out = []
    with pdfplumber.open(io.BytesIO(file_bytes)) as pdf:
        for page_num, page in enumerate(pdf.pages, start=1):
            t = page.extract_text()
            if not t:
                continue
            for c in chunk_text(t):
                out.append((c, page_num))
    return out


# ----------------------------
# Main Ingest
# ----------------------------

async def ingest_files(company: str, upload_files: List[UploadFile]):
    total_chunks = 0
    processed_files = []

    os.makedirs(DATA_DIR, exist_ok=True)
    company_dir = os.path.join(DATA_DIR, company)
    os.makedirs(company_dir, exist_ok=True)

    for file in upload_files:
        # save uploaded file to disk
        file_bytes = await file.read()
        dest_path = os.path.join(company_dir, file.filename)
        with open(dest_path, "wb") as f:
            f.write(file_bytes)

        processed_files.append(file.filename)

        # extract chunks
        chunks = extract_chunks(file_bytes)

        # batch arrays
        ids = []
        docs = []
        metas = []
        embeds = []

        for idx, (text, page) in enumerate(chunks):
            cid = str(uuid4())[:8]
            ids.append(cid)
            docs.append(text)
            metas.append({
                "company": company,
                "document": file.filename,
                "page": page,
                "chunk_index": idx,
            })
            embeds.append(EMBEDDER.encode(text).tolist())

        # add to Chroma once
        if ids:
            collection.add(
                ids=ids,
                documents=docs,
                metadatas=metas,
                embeddings=embeds,
            )

        total_chunks += len(ids)

    # return (files_processed, added_chunks)
    return processed_files, total_chunks
