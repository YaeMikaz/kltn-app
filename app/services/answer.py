"""
Hoàn thiện câu trả lời của LLM trước khi gửi cho app.

Các dòng ghi nguồn do backend tự gắn để không phụ thuộc việc LLM có nhớ ghi hay không.
"""

from typing import Dict, List, Optional

from app.services import drugs, rag
from app.services.prompt import OUT_OF_SCOPE_REPLY


def finalize(text: str, passages: List[Dict], label: Optional[str]) -> str:
    if OUT_OF_SCOPE_REPLY in text:
        return text

    notes = []
    if drugs.mentions_drug(text, label):
        notes.append(f"Tên thuốc theo Danh mục thuốc bảo vệ thực vật được phép sử dụng ({drugs.SOURCE}).")
    sources = rag.format_sources(passages)
    if sources:
        notes.append(sources)

    return "\n\n".join([text.strip(), "\n".join(notes)]) if notes else text
