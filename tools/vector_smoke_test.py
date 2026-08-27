#!/usr/bin/env python3
"""Development-only pgvector retrieval check; not the final Vector Search tool."""
from __future__ import annotations
import argparse, os
from ingest_documents import embed
def main() -> int:
 p=argparse.ArgumentParser(); p.add_argument("question"); p.add_argument("--database-url",default=os.getenv("DATABASE_URL")); p.add_argument("--ollama-url",default=os.getenv("OLLAMA_BASE_URL","http://localhost:11434")); p.add_argument("--model",default=os.getenv("OLLAMA_EMBEDDING_MODEL","nomic-embed-text:latest")); p.add_argument("--limit",type=int,default=5); a=p.parse_args()
 if not a.database_url: raise SystemExit("DATABASE_URL is required")
 import psycopg
 v=str(embed(a.question,a.ollama_url,a.model))
 with psycopg.connect(a.database_url) as conn, conn.cursor() as cur:
  cur.execute("SELECT doc_id,chunk_index,content,1-(embedding <=> %s::vector) AS similarity FROM document_chunks WHERE embedding IS NOT NULL ORDER BY embedding <=> %s::vector LIMIT %s",(v,v,a.limit))
  for doc,index,content,similarity in cur.fetchall(): print(f"[{doc}#{index}] similarity={similarity:.4f}\n{content}\n")
 return 0
if __name__ == "__main__": raise SystemExit(main())
