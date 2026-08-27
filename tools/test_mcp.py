#!/usr/bin/env python3
from __future__ import annotations
import asyncio, json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from mcp import Client
from server import mcp

async def main() -> None:
    async with Client(mcp) as client:
        result = await client.call_tool("vector_search", {"question": "API 인증 방식은 뭐야?"})
        payload = result.structured_content
        if payload is None:
            payload = [item.model_dump() for item in result.content]
        print(json.dumps(payload, ensure_ascii=False))
asyncio.run(main())
