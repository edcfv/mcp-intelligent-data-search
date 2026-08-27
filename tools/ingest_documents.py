#!/usr/bin/env python3
"""Company-X Markdown → Ollama → document_chunks; backend-stack independent."""
from __future__ import annotations
import argparse, json, os, re, sys, urllib.error, urllib.request
from dataclasses import dataclass
from pathlib import Path

DIMENSION = 768  # Exact document_chunks.embedding type in supplied 01-schema.sql: vector(768)

@dataclass
class Chunk:
    doc_id: str; index: int; content: str; metadata: dict

def chunks(path: Path, size: int, overlap: int) -> list[Chunk]:
    text = path.read_text(encoding="utf-8").strip()
    title = next((x[2:].strip() for x in text.splitlines() if x.startswith("# ")), path.stem)
    blocks = [x.strip() for x in re.split(r"(?m)(?=^#{1,3}\\s)", text) if x.strip()]
    parts, buf = [], ""
    for block in blocks:
        segments = [block] if len(block) <= size else [block[n:n+size] for n in range(0, len(block), size-overlap)]
        for segment in segments:
            if not buf: buf = segment
            elif len(buf) + len(segment) + 2 <= size: buf += "\n\n" + segment
            else:
                parts.append(buf); buf = (buf[-overlap:] + "\n\n" + segment).strip()
    if buf: parts.append(buf)
    return [Chunk(path.stem, i, x, {"filename": path.name, "source": str(path), "title": title, "chunk_index": i}) for i, x in enumerate(parts) if x.strip()]

def embed(text: str, url: str, model: str) -> list[float]:
    req = urllib.request.Request(url.rstrip("/") + "/api/embed", data=json.dumps({"model": model, "input": text}).encode(), headers={"Content-Type":"application/json"})
    try:
        with urllib.request.urlopen(req, timeout=90) as r: vector = json.load(r)["embeddings"][0]
    except (urllib.error.URLError, KeyError, IndexError) as e: raise RuntimeError(f"Ollama embedding failed: {e}") from e
    if len(vector) != DIMENSION: raise RuntimeError(f"Ollama dimension={len(vector)}, required vector({DIMENSION})")
    return vector

def main() -> int:
    p = argparse.ArgumentParser(); p.add_argument("--dataset", type=Path, required=True); p.add_argument("--database-url", default=os.getenv("DATABASE_URL")); p.add_argument("--ollama-url", default=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")); p.add_argument("--model", default=os.getenv("OLLAMA_EMBEDDING_MODEL", "nomic-embed-text:latest")); p.add_argument("--chunk-size", type=int, default=1200); p.add_argument("--overlap", type=int, default=160); p.add_argument("--dry-run", action="store_true"); a = p.parse_args()
    if not 0 <= a.overlap < a.chunk_size: raise SystemExit("overlap must be non-negative and smaller than chunk-size")
    docs = sorted((a.dataset / "documents").glob("DOC-*.md"))
    if len(docs) != 40: raise SystemExit(f"Expected 40 documents; found {len(docs)}")
    all_chunks = [c for doc in docs for c in chunks(doc, a.chunk_size, a.overlap)]
    print(f"documents={len(docs)} chunks={len(all_chunks)}")
    if a.dry_run: return 0
    if not a.database_url: raise SystemExit("DATABASE_URL is required")
    try: import psycopg
    except ImportError: raise SystemExit("Install tools/requirements.txt first")
    with psycopg.connect(a.database_url) as conn:
      with conn.cursor() as cur:
        for doc in docs:
          doc_chunks = [c for c in all_chunks if c.doc_id == doc.stem]
          # The supplied schema has no unique key for chunks: replace this document only for idempotent re-runs.
          cur.execute("DELETE FROM document_chunks WHERE doc_id = %s", (doc.stem,))
          for c in doc_chunks:
            cur.execute("INSERT INTO document_chunks (doc_id, chunk_index, content, embedding, metadata) VALUES (%s,%s,%s,%s::vector,%s::jsonb)", (c.doc_id,c.index,c.content,str(embed(c.content,a.ollama_url,a.model)),json.dumps(c.metadata,ensure_ascii=False)))
          conn.commit(); print(f"loaded {doc.stem}: {len(doc_chunks)}")
    print(f"inserted={len(all_chunks)} embedding_dimension={DIMENSION}"); return 0
if __name__ == "__main__":
  try: raise SystemExit(main())
  except Exception as e: print(f"ERROR: {e}", file=sys.stderr); raise SystemExit(1)
