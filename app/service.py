"""One reusable Router → Tool entry point for MCP and HTTP."""
from __future__ import annotations

from app.router import route
from app.vector_search import default_search

search = default_search()


def not_implemented(tool: str) -> dict:
    return {"answer": f"{tool} 핵심 로직은 아직 구현되지 않았습니다.", "raw_data": {"status": "NOT_IMPLEMENTED"}, "source": "Company-X demo", "tool": tool}


def vector_search(question: str, top_k: int = 5) -> dict:
    results = search.search(question, top_k)
    first = results[0]
    raw = [{"doc_id": r.doc_id, "chunk_index": r.chunk_index, "title": r.title, "source": r.source, "content": r.content, "similarity": round(r.similarity, 4)} for r in results]
    return {"answer": f"{first.title}: {first.content[:700]}", "raw_data": {"results": raw}, "source": first.source, "tool": "vector_search"}


def query(question: str, top_k: int = 5) -> dict:
    selected = route(question).tool
    if selected == "vector_search":
        return vector_search(question, top_k)
    return not_implemented(selected)
