from pydantic import BaseModel
from typing import List, Optional


class ChatRequest(BaseModel):
    session_id: str
    message: str


class SourceChunk(BaseModel):
    filename: str
    page: int
    text: str


class ChatResponse(BaseModel):
    answer: str
    sources: List[SourceChunk]


class DocumentInfo(BaseModel):
    doc_id: str
    filename: str
    pages: Optional[int] = None
    chunks: int
