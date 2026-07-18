"""
Vector store wrapper around a persistent local Chroma collection.

Chroma is used because it needs zero external infrastructure (embedded,
file-backed), which matters a lot for a free-tier deploy. Embeddings are
computed locally via Chroma's built-in ONNX MiniLM embedding function
(same all-MiniLM-L6-v2 model as sentence-transformers, but running on
onnxruntime instead of torch). This is a deliberate choice for free-tier
hosting: torch + sentence-transformers alone uses 400-500MB of RAM just to
load, which blows past Render/Railway/HF Spaces' 512MB free-tier cap. The
ONNX path avoids installing torch entirely, cutting both image size and
runtime memory dramatically, with no external embedding API required.
"""
import chromadb
from chromadb.utils import embedding_functions
from .config import settings


class VectorStore:
    def __init__(self):
        self.client = chromadb.PersistentClient(path=settings.CHROMA_DIR)
        self.embed_fn = embedding_functions.DefaultEmbeddingFunction()
        self.collection = self.client.get_or_create_collection(
            name="opspilot_docs",
            embedding_function=self.embed_fn,
        )

    def add_chunks(self, doc_id: str, filename: str, chunks: list):
        ids, docs, metas = [], [], []
        for i, c in enumerate(chunks):
            ids.append(f"{doc_id}_{i}")
            docs.append(c["text"])
            metas.append({"doc_id": doc_id, "filename": filename, "page": c["page"]})
        if docs:
            self.collection.add(ids=ids, documents=docs, metadatas=metas)

    def query(self, query_text: str, top_k: int = 5):
        results = self.collection.query(query_texts=[query_text], n_results=top_k)
        docs = results.get("documents", [[]])[0]
        metas = results.get("metadatas", [[]])[0]
        return [
            {"text": text, "filename": meta["filename"], "page": meta["page"]}
            for text, meta in zip(docs, metas)
        ]

    def delete_document(self, doc_id: str):
        self.collection.delete(where={"doc_id": doc_id})

    def list_documents(self):
        data = self.collection.get()
        seen = {}
        for meta in data.get("metadatas", []):
            doc_id = meta["doc_id"]
            if doc_id not in seen:
                seen[doc_id] = {"doc_id": doc_id, "filename": meta["filename"], "chunks": 0}
            seen[doc_id]["chunks"] += 1
        return list(seen.values())


vector_store = VectorStore()
