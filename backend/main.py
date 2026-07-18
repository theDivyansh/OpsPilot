import os
import uuid
import shutil
from typing import List

from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import StreamingResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .config import settings
from .models import ChatRequest
from .pdf_utils import extract_pages
from .chunking import chunk_document
from .vectorstore import vector_store
from .memory import memory_store
from .llm import condense_question, stream_answer

app = FastAPI(title="OpsPilot API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

os.makedirs(settings.UPLOAD_DIR, exist_ok=True)


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/documents/upload")
async def upload_documents(files: List[UploadFile] = File(...)):
    uploaded = []
    for file in files:
        if not file.filename.lower().endswith(".pdf"):
            raise HTTPException(400, f"{file.filename} is not a PDF")

        doc_id = str(uuid.uuid4())[:8]
        save_path = os.path.join(settings.UPLOAD_DIR, f"{doc_id}_{file.filename}")
        with open(save_path, "wb") as f:
            shutil.copyfileobj(file.file, f)

        pages = extract_pages(save_path)
        chunks = chunk_document(pages, settings.CHUNK_SIZE, settings.CHUNK_OVERLAP)
        if not chunks:
            raise HTTPException(400, f"No extractable text found in {file.filename} (is it a scanned image PDF?)")

        vector_store.add_chunks(doc_id, file.filename, chunks)
        uploaded.append({
            "doc_id": doc_id,
            "filename": file.filename,
            "pages": len(pages),
            "chunks": len(chunks),
        })
    return {"documents": uploaded}


@app.get("/documents")
def list_documents():
    return {"documents": vector_store.list_documents()}


@app.delete("/documents/{doc_id}")
def delete_document(doc_id: str):
    vector_store.delete_document(doc_id)
    return {"status": "deleted", "doc_id": doc_id}


@app.post("/chat/stream")
async def chat_stream(req: ChatRequest):
    history = memory_store.get_history(req.session_id)

    try:
        standalone_q = condense_question(history, req.message)
    except Exception as e:
        raise HTTPException(502, f"LLM error during query rewriting: {e}")

    chunks = vector_store.query(standalone_q, top_k=settings.TOP_K)

    if not chunks:
        def empty_gen():
            msg = "I couldn't find any relevant information in the uploaded documents for that question."
            memory_store.add_turn(req.session_id, "user", req.message)
            memory_store.add_turn(req.session_id, "assistant", msg)
            yield msg
        return StreamingResponse(empty_gen(), media_type="text/plain")

    def gen():
        full_answer = ""
        try:
            for token in stream_answer(standalone_q, chunks, history):
                full_answer += token
                yield token
        except Exception as e:
            yield f"\n\n[Error generating answer: {e}]"
        memory_store.add_turn(req.session_id, "user", req.message)
        memory_store.add_turn(req.session_id, "assistant", full_answer)

    return StreamingResponse(gen(), media_type="text/plain")


@app.post("/session/{session_id}/clear")
def clear_session(session_id: str):
    memory_store.clear(session_id)
    return {"status": "cleared"}


if os.path.isdir("frontend"):
    app.mount("/", StaticFiles(directory="frontend", html=True), name="frontend")
