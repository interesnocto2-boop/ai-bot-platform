"""
RAG pipeline: загрузка документов → чанкование → ChromaDB → retrieval.
"""
import os
import hashlib
from pathlib import Path
import chromadb
from chromadb.utils import embedding_functions
from pypdf import PdfReader
from docx import Document as DocxDocument
from app.core.config import settings

os.makedirs(settings.chroma_path, exist_ok=True)

_client = chromadb.PersistentClient(path=settings.chroma_path)
_ef = embedding_functions.DefaultEmbeddingFunction()

CHUNK_SIZE = 500
CHUNK_OVERLAP = 50


def _get_collection(bot_id: str):
    name = f"bot_{bot_id.replace('-', '_')}"
    return _client.get_or_create_collection(name=name, embedding_function=_ef)


def _chunk_text(text: str) -> list[str]:
    words = text.split()
    chunks, i = [], 0
    while i < len(words):
        chunk = " ".join(words[i: i + CHUNK_SIZE])
        chunks.append(chunk)
        i += CHUNK_SIZE - CHUNK_OVERLAP
    return [c for c in chunks if c.strip()]


def _extract_text(filename: str, content: bytes) -> str:
    ext = Path(filename).suffix.lower()
    if ext == ".pdf":
        import io
        reader = PdfReader(io.BytesIO(content))
        return "\n".join(p.extract_text() or "" for p in reader.pages)
    elif ext in (".docx",):
        import io
        doc = DocxDocument(io.BytesIO(content))
        return "\n".join(p.text for p in doc.paragraphs)
    else:
        return content.decode("utf-8", errors="ignore")


def add_document(bot_id: str, filename: str, content: bytes) -> int:
    text = _extract_text(filename, content)
    chunks = _chunk_text(text)
    col = _get_collection(bot_id)
    ids = [hashlib.md5(f"{filename}:{i}:{c[:50]}".encode()).hexdigest() for i, c in enumerate(chunks)]
    col.upsert(documents=chunks, ids=ids, metadatas=[{"source": filename}] * len(chunks))
    return len(chunks)


def add_qa(bot_id: str, question: str, answer: str):
    col = _get_collection(bot_id)
    doc_id = hashlib.md5(f"qa:{question}".encode()).hexdigest()
    col.upsert(
        documents=[f"Q: {question}\nA: {answer}"],
        ids=[doc_id],
        metadatas=[{"source": "qa_pair"}],
    )


def retrieve(bot_id: str, query: str, top_k: int = 4) -> str:
    col = _get_collection(bot_id)
    if col.count() == 0:
        return ""
    results = col.query(query_texts=[query], n_results=min(top_k, col.count()))
    docs = results.get("documents", [[]])[0]
    return "\n\n---\n\n".join(docs)


def list_sources(bot_id: str) -> list[str]:
    col = _get_collection(bot_id)
    if col.count() == 0:
        return []
    result = col.get(include=["metadatas"])
    sources = {m.get("source", "unknown") for m in result["metadatas"]}
    return sorted(sources)


def delete_bot_knowledge(bot_id: str):
    name = f"bot_{bot_id.replace('-', '_')}"
    try:
        _client.delete_collection(name)
    except Exception:
        pass
