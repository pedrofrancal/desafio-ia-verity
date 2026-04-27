"""RAG contract types."""
from __future__ import annotations

from pydantic import BaseModel


class ExamSearchResult(BaseModel):
    """Returned by the RAG MCP search_exams tool."""

    code: str
    name: str
    category: str
    score: float
