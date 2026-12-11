"""
RAG: tìm đoạn tài liệu khuyến nông liên quan đến câu hỏi.

Tài liệu nằm trong data/documents/, mỗi bệnh một file, mỗi mục "##" là một đoạn.
Vector lưu bằng ChromaDB trong data/chroma/ và tự tạo lại khi tài liệu thay đổi.
"""

import hashlib
import json
import logging
import os
from pathlib import Path
from typing import Dict, List, Optional

import chromadb

from app.services.knowledge import DISEASE_KNOWLEDGE

DATA_DIR = Path(__file__).resolve().parents[2] / "data"
DOCUMENTS_DIR = DATA_DIR / "documents"
DB_PATH = DATA_DIR / "chroma"
EMBEDDING_MODEL = "models/gemini-embedding-001"
TOP_K = 3

logger = logging.getLogger(__name__)


def load_chunks() -> List[Dict]:
    """Đọc toàn bộ tài liệu thành danh sách đoạn."""
    chunks = []
    for path in sorted(DOCUMENTS_DIR.glob("*.md")):
        header, *sections = path.read_text(encoding="utf-8").split("\n## ")
        label = header.split("nhan:", 1)[1].strip()
        title = header.splitlines()[0].lstrip("# ").strip()
        for number, section in enumerate(sections):
            head, text = section.split("\n\n", 1)
            heading, *fields = head.splitlines()
            meta = dict(line.split(":", 1) for line in fields)
            chunks.append({
                "id": f"{path.stem}-{number}",
                "label": label,
                "title": f"{title}: {heading}",
                "text": text.strip(),
                "source": meta["nguon"].strip(),
                "verified": meta["xac_minh"].strip() == "co",
            })
    return chunks


def gemini_embed(texts: List[str], task: str) -> List[List[float]]:
    import google.generativeai as genai

    genai.configure(api_key=os.environ["GEMINI_API_KEY"])
    return genai.embed_content(model=EMBEDDING_MODEL, content=texts, task_type=task)["embedding"]


def _collection(embed, db_path):
    """Mở kho vector; nạp lại nếu nội dung tài liệu đã đổi."""
    chunks = load_chunks()
    version = hashlib.sha256(json.dumps(chunks, ensure_ascii=False).encode()).hexdigest()[:16]
    client = chromadb.PersistentClient(path=str(db_path))
    name = f"tai_lieu_{version}"
    collection = client.get_or_create_collection(name, embedding_function=None, metadata={"hnsw:space": "cosine"})
    if collection.count() != len(chunks):
        vectors = embed([f"{c['title']}\n{c['text']}" for c in chunks], "retrieval_document")
        collection.upsert(
            ids=[c["id"] for c in chunks],
            embeddings=vectors,
            documents=[c["text"] for c in chunks],
            metadatas=[{k: c[k] for k in ("label", "title", "source", "verified")} for c in chunks],
        )
        for old in client.list_collections():
            if old.name != name:
                client.delete_collection(old.name)
    return collection


def retrieve(question: str, label: Optional[str], embed=gemini_embed, db_path=DB_PATH) -> List[Dict]:
    """
    Lấy tối đa TOP_K đoạn của đúng bệnh (hoặc đoạn chung của cây đó), gần câu hỏi nhất.
    Lỗi mạng hay lỗi kho vector thì trả về rỗng để chatbot vẫn trả lời được.
    """
    if label not in DISEASE_KNOWLEDGE:
        return []
    plant = DISEASE_KNOWLEDGE[label]["plant"]
    try:
        collection = _collection(embed, db_path)
        result = collection.query(
            query_embeddings=embed([question], "retrieval_query"),
            n_results=TOP_K,
            where={"label": {"$in": [label, f"chung:{plant}"]}},
        )
    except Exception:
        logger.warning("Không tra cứu được tài liệu", exc_info=True)
        return []
    return [{**meta, "text": text} for text, meta in zip(result["documents"][0], result["metadatas"][0])]


def format_sources(passages: List[Dict]) -> str:
    """Dòng liệt kê tài liệu đã đưa cho LLM (không phải câu nào cũng dùng hết)."""
    names = dict.fromkeys(
        p["source"] if p["verified"] else f"{p['source']} (chưa xác minh)" for p in passages
    )
    return f"Tài liệu đã tra cứu: {'; '.join(names)}" if names else ""
