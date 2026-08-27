# MCP 기반 통합 지능형 데이터 검색 플랫폼

## 프로젝트 소개

Company-X의 정형·비정형·관계 데이터를 자연어로 검색하기 위한 MCP 기반 지능형 데이터 검색 플랫폼입니다. 사용자 질문은 규칙 기반 Router가 분석하고, 선택된 MCP Tool 또는 HTTP API 공통 서비스로 전달됩니다.

현재 데모에서는 Vector Search가 실제 구현되어 있습니다. Company-X Markdown 문서 40건을 Ollama `nomic-embed-text`로 임베딩하고, 로컬 embedding cache와 cosine similarity를 사용해 의미 기반 검색을 수행합니다.

## 주요 기능

### 구현 완료

- 공식 MCP Python SDK 기반 MCP Server
- Rule-based Router (`questions.json` 30/30, 100%)
- Ollama embedding 및 `nomic-embed-text:latest`
- Company-X Markdown 40건 Vector Search
- 로컬 embedding cache
- `POST /api/query` HTTP API
- Stitch 기반 정적 Chat UI
- Tool·Source·Raw Data Details 표시

### 현재 제한사항

- PostgreSQL/pgvector 런타임 검증은 대기 중입니다.
- 현재 Vector Search는 in-memory embedding cache fallback으로 동작합니다.
- NL2SQL core logic은 `NOT_IMPLEMENTED`입니다.
- Knowledge Graph core logic은 `NOT_IMPLEMENTED`입니다.

## Architecture

```text
User
  ↓
Frontend (HTML / JavaScript)
  ↓  POST /api/query
HTTP API (Starlette)
  ↓
Rule-based Router
  ↓
MCP Tool / shared query service
  ↓
Vector Search
  ↓
Ollama + nomic-embed-text
  ↓
Embedding Cache (in memory + .cache JSON)
  ↓
Company-X Markdown Documents (40)
```

PostgreSQL + pgvector는 원래 영속 벡터 저장소로 구성되어 있으며 관련 SQL·ingestion 도구가 포함되어 있습니다. 다만 현재 로컬 데모는 런타임 검증 전까지 in-memory fallback을 사용합니다.

## 기술 스택

### Backend

- Python
- Starlette
- Uvicorn
- Official MCP Python SDK

### AI / Search

- Ollama
- `nomic-embed-text:latest`
- Cosine Similarity

### Frontend

- HTML
- JavaScript
- Tailwind CSS CDN

### Data

- Company-X Dataset
- PostgreSQL + pgvector (configured/planned, runtime verification pending)

## 프로젝트 구조

```text
.
├── app/
│   ├── router.py              # Rule-based routing
│   ├── service.py             # Shared HTTP/MCP query service
│   └── vector_search.py       # Ollama cache and cosine search
├── companyx-dataset-v1.0/
│   ├── documents/             # DOC-001.md ~ DOC-040.md
│   ├── graph/
│   ├── sql/
│   └── questions.json
├── frontend/index.html        # Stitch Chat UI
├── tools/
│   ├── ingest_documents.py    # PostgreSQL ingestion utility
│   ├── test_mcp.py
│   ├── test_router.py
│   └── requirements.txt
├── server.py                  # HTTP API and MCP server
├── .env.example
└── LICENSE
```

## 실행 방법

### 1. Python 환경과 의존성 설치

```bash
python3 -m venv .venv
.venv/bin/pip install -r tools/requirements.txt
```

### 2. 환경변수 설정

```bash
cp .env.example .env
```

`.env`에서 `COMPANYX_DATASET_DIR`을 프로젝트의 실제 데이터셋 절대경로로 설정합니다.

```dotenv
COMPANYX_DATASET_DIR=/absolute/path/to/companyx-dataset-v1.0
OLLAMA_BASE_URL=http://localhost:11434
OLLAMA_EMBEDDING_MODEL=nomic-embed-text:latest
```

### 3. Ollama 실행 및 모델 준비

```bash
ollama serve
ollama pull nomic-embed-text:latest
```

이미 Ollama가 실행 중이면 `ollama serve`는 생략합니다.

### 4. Backend 실행

```bash
.venv/bin/python -m uvicorn server:app --host 127.0.0.1 --port 8765
```

### 5. Frontend 실행

별도 터미널에서 실행합니다.

```bash
python3 -m http.server 5500 -d frontend --bind 127.0.0.1
```

브라우저에서 `http://127.0.0.1:5500`을 엽니다.

## API

### `POST /api/query`

Request:

```json
{
  "question": "API 인증 방식은 뭐야?"
}
```

Response shape:

```json
{
  "answer": "...",
  "raw_data": {
    "results": []
  },
  "source": "...",
  "tool": "vector_search"
}
```

## MCP Tools

| Tool | 상태 | 설명 |
| --- | --- | --- |
| `vector_search` | Implemented | Company-X Markdown의 Ollama semantic search |
| `route_question` | Implemented | Rule-based Router의 선택 결과 |
| `nl2sql` | NOT_IMPLEMENTED | 핵심 SQL 생성·실행 로직 대기 |
| `knowledge_graph` | NOT_IMPLEMENTED | 그래프 탐색 핵심 로직 대기 |

## 테스트

### Router

- `questions.json`: 30 / 30
- Accuracy: 100%

```bash
.venv/bin/python tools/test_router.py --dataset "$COMPANYX_DATASET_DIR"
```

### Vector Search

| 항목 | 결과 |
| --- | --- |
| 질문 | `API 인증 방식은 뭐야?` |
| Tool | `vector_search` |
| Top-1 | `DOC-015 Product-D1 API 레퍼런스` |
| Similarity | `0.7469` |
| Embedding | 768 dimensions |

### MCP

```bash
.venv/bin/python tools/test_mcp.py
```

## Demo

1. 브라우저에서 질문을 입력합니다.
2. Frontend가 `POST /api/query`를 호출합니다.
3. Router가 Tool을 선택합니다.
4. Vector Search가 문서를 검색해 answer, source, raw data를 반환합니다.
5. UI는 선택 Tool, `DOC-015.md` 같은 Source chip, Details JSON을 표시합니다.

## 현재 제한사항

PostgreSQL/pgvector 영속 저장소는 구성 파일과 SQL 스키마만 준비되어 있으며, 실제 로컬 runtime 검증은 완료되지 않았습니다. NL2SQL 및 Knowledge Graph의 핵심 로직은 아직 구현되지 않았습니다.

## 향후 개선

- PostgreSQL/pgvector persistent vector store
- NL2SQL
- Knowledge Graph
- TACC
- Ranking / reranking

## License

프로젝트 코드에는 [MIT License](LICENSE)를 적용합니다. Company-X 데이터셋은 별도 배포 조건을 따르며, 해당 데이터셋의 README와 라이선스 고지를 확인해야 합니다.
