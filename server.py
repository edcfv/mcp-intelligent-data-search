"""HTTP API plus official MCP SDK server for the minimal Company-X demo."""
from __future__ import annotations

from dotenv import load_dotenv
from mcp.server import MCPServer
from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.middleware.cors import CORSMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse
from starlette.routing import Mount, Route

from app.router import route
from app.service import not_implemented, query, vector_search

load_dotenv()
mcp = MCPServer("Company-X Search Demo")


@mcp.tool(name="vector_search")
def vector_search_mcp(question: str, top_k: int = 5) -> dict:
    """Search Company-X Markdown documents with local Ollama embeddings."""
    return vector_search(question, top_k)


@mcp.tool()
def route_question(question: str) -> dict:
    """Return the rules-based tool selection for a question."""
    selection = route(question)
    return {"answer": selection.reason, "raw_data": {"reason": selection.reason}, "source": "rules-based-router", "tool": selection.tool}


@mcp.tool()
def nl2sql(question: str) -> dict:
    """Placeholder: the team NL2SQL implementation has not yet been wired."""
    return not_implemented("nl2sql")


@mcp.tool()
def knowledge_graph(question: str) -> dict:
    """Placeholder: the team graph implementation has not yet been wired."""
    return not_implemented("knowledge_graph")


async def api_query(request: Request) -> JSONResponse:
    try:
        payload = await request.json()
        question = payload.get("question")
        if not isinstance(question, str) or not question.strip():
            return JSONResponse({"error": "question must be a non-empty string"}, status_code=400)
        return JSONResponse(query(question, int(payload.get("top_k", 5))))
    except ValueError:
        return JSONResponse({"error": "invalid JSON body"}, status_code=400)


app = Starlette(
    routes=[Route("/api/query", api_query, methods=["POST"]), Mount("/", app=mcp.streamable_http_app())],
    middleware=[Middleware(CORSMiddleware, allow_origins=["http://127.0.0.1:5500", "http://localhost:5500"], allow_methods=["POST"], allow_headers=["Content-Type"])],
)
