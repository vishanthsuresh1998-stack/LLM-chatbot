from typing import List
from fastapi import FastAPI, UploadFile, File, Form
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from rag_groq import answer_question
from doc_ingest import ingest_files


app = FastAPI(
    title="Annual Report Analysis API",
    description="Upload annual reports and ask questions with citations.",
)

# ----- CORS -----
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # during development
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ----- Pydantic Models -----
class QuestionRequest(BaseModel):
    question: str


class Citation(BaseModel):
    document: str
    page: str | int
    company: str | None = None


class AnswerResponse(BaseModel):
    answer: str
    citations: List[Citation]


class UploadResponse(BaseModel):
    message: str
    files_processed: List[str]
    added_chunks: int


# ----- Routes -----
@app.post("/ask", response_model=AnswerResponse)
def ask_question(payload: QuestionRequest):
    """
    Accepts a question from frontend, runs RAG,
    returns answer + safe citation list.
    """
    result = answer_question(payload.question)

    # LLM answer
    answer = result.get("answer", "")

    # RAG sources
    sources = result.get("sources") or []

    citations: List[Citation] = []

    for src in sources:
        meta = src.get("metadata") or {}

        document = meta.get("document") or "Unknown"
        page = meta.get("page") or "N/A"
        company = meta.get("company") or None

        citations.append(
            Citation(
                document=document,
                page=page,
                company=company,
            )
        )

    return AnswerResponse(
        answer=answer,
        citations=citations
    )


@app.post("/upload", response_model=UploadResponse)
async def upload_documents(
    company: str = Form(...),
    files: List[UploadFile] = File(...)
):
    """
    Upload documents for a company and ingest into Chroma DB.
    Supports multiple files at once.
    """
    files_processed, num_chunks = await ingest_files(company, files)

    return UploadResponse(
        message="Upload successful.",
        files_processed=files_processed,
        added_chunks=num_chunks,
    )


@app.get("/health")
def health_check():
    return {"status": "ok"}


# ---- Run Server ----
if __name__ == "__main__":
    import uvicorn
    print("🚀 Starting server at http://localhost:8000")
    uvicorn.run("server:app", host="0.0.0.0", port=8000, reload=True)


