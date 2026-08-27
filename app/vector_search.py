"""Local Ollama-backed Company-X Markdown search with a compact JSON cache."""
from __future__ import annotations

import hashlib
import json
import math
import os
import sys
from dataclasses import asdict, dataclass
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1] / "tools"
sys.path.insert(0, str(TOOLS))
from ingest_documents import DIMENSION, chunks, embed  # noqa: E402


@dataclass
class Result:
    doc_id: str
    chunk_index: int
    title: str
    source: str
    content: str
    similarity: float


class VectorSearch:
    def __init__(self, dataset: Path, cache_path: Path, ollama_url: str, model: str):
        self.dataset, self.cache_path = dataset, cache_path
        self.ollama_url, self.model = ollama_url, model
        self.items: list[tuple[dict, list[float]]] = []

    def _fingerprint(self) -> str:
        digest = hashlib.sha256()
        for path in sorted((self.dataset / "documents").glob("DOC-*.md")):
            digest.update(path.name.encode())
            digest.update(path.read_bytes())
        return digest.hexdigest()

    def load(self) -> None:
        fingerprint = self._fingerprint()
        if self.cache_path.exists():
            cached = json.loads(self.cache_path.read_text(encoding="utf-8"))
            if cached.get("fingerprint") == fingerprint and cached.get("model") == self.model:
                self.items = [(x["chunk"], x["embedding"]) for x in cached["items"]]
                return
        records = []
        for path in sorted((self.dataset / "documents").glob("DOC-*.md")):
            for chunk in chunks(path, 1200, 160):
                records.append({"chunk": asdict(chunk), "embedding": embed(chunk.content, self.ollama_url, self.model)})
        if len(records) != 40 or any(len(x["embedding"]) != DIMENSION for x in records):
            raise RuntimeError("Expected 40 Company-X chunks with 768-dimensional embeddings")
        self.cache_path.parent.mkdir(parents=True, exist_ok=True)
        self.cache_path.write_text(json.dumps({"fingerprint": fingerprint, "model": self.model, "items": records}, ensure_ascii=False), encoding="utf-8")
        self.items = [(x["chunk"], x["embedding"]) for x in records]

    def search(self, question: str, limit: int = 5) -> list[Result]:
        if not self.items:
            self.load()
        query = embed(question, self.ollama_url, self.model)
        query_norm = math.sqrt(sum(value * value for value in query))
        scored = []
        for chunk, vector in self.items:
            similarity = sum(a * b for a, b in zip(query, vector)) / (query_norm * math.sqrt(sum(x * x for x in vector)))
            scored.append(Result(chunk["doc_id"], chunk["index"], chunk["metadata"]["title"], chunk["metadata"]["source"], chunk["content"], similarity))
        return sorted(scored, key=lambda value: value.similarity, reverse=True)[:limit]


def default_search() -> VectorSearch:
    root = Path(__file__).resolve().parents[1]
    dataset = Path(os.getenv("COMPANYX_DATASET_DIR", root / "companyx-dataset-v1.0"))
    return VectorSearch(dataset, root / ".cache" / "companyx_embeddings.json", os.getenv("OLLAMA_BASE_URL", "http://localhost:11434"), os.getenv("OLLAMA_EMBEDDING_MODEL", "nomic-embed-text:latest"))
