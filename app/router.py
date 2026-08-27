"""Small, explainable router calibrated against Company-X questions.json."""
from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Route:
    tool: str
    reason: str


VECTOR_TERMS = (
    "장애", "원인", "설치", "방법", "백업", "api", "인증", "회의", "제안서", "매뉴얼",
    "문서", "기술 문서", "취약점", "ssl", "성능 최적", "db 튜닝", "일정 지연",
)
GRAPH_TERMS = (
    "사용 중인 제품", "사용하는 고객", "소속 직원", "담당 엔지니어", "관련된 프로젝트",
    "이슈 현황", "기술 지원 이슈", "팀장은", "이끄는 직원", "가장 많은 고객", "관계", "연결",
)


def route(question: str) -> Route:
    normalized = question.lower().strip()
    if any(term in normalized for term in GRAPH_TERMS):
        return Route("knowledge_graph", "entity relationship / multi-hop wording")
    if any(term in normalized for term in VECTOR_TERMS):
        return Route("vector_search", "document or operational-knowledge wording")
    return Route("nl2sql", "default: structured aggregation/filter/list question")
