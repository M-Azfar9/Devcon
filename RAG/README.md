## RAG Event Chatbot (F14 Only)

This Django service implements **F14: Event Chatbot (RAG-Based)** from the high-level design.  
It is intentionally **scoped only to the chatbot** and is safe to run as a standalone backend.

---

### 1. Architecture Overview

- **Framework**: Django 5 + Django REST Framework
- **App**: `chatbot`
- **RAG Style**:
  - **Hierarchical RAG**:
    - **Level 1 – Domain Routing** (`DomainRouter`):
      - Routes each query to one of: `schedule`, `sessions`, `speakers`, `venue`, `policies`, `faq`
      - Rule-based, low-latency, deterministic (no external models)
    - **Level 2 – Fine-Grained Retrieval** (`HybridRetriever`):
      - Works *within* the selected domain only
      - Always filters by `tenant_id` and `event_id`
  - **Hybrid RAG**:
    - **Vector search**: FAISS over Google Gemini embeddings (`models/text-embedding-004`)
    - **Keyword search**: BM25 (`rank_bm25`) over the same chunks
    - **Fusion**: Reciprocal Rank Fusion (RRF) combining vector + lexical ranks

**Data Model (RAG inputs)**:
- `DocumentChunk`:
  - `tenant_id` (string)
  - `event_id` (string)
  - `document_type` (`schedule` / `sessions` / `speakers` / `venue` / `policies` / `faq` / `other`)
  - `section` (short label – track, room, heading, etc.)
  - `source_id` (optional – session id, speaker id, etc.)
  - `source_filename` (optional – uploaded file name)
  - `content` (chunked text)

**Chat Models**:
- `ChatSession`: logical chat session (stateless API uses `session_id` as correlation key).
- `ChatMessage`: stored conversation history for `/chat/history`.
- `RetrievalLog`: internal log of:
  - query
  - domain used (from Level 1 routing)
  - retrieved chunks + scores (vector / BM25 / fused)

**AI Components**:
- **Embeddings**: `EmbeddingService` (Google Generative AI SDK)
  - Model: `models/text-embedding-004`
  - Justification: high-quality semantic embeddings, matches HLD, stable API
- **Vector DB**: FAISS (in-memory index per `(tenant_id, event_id, domain)`)
- **Keyword Index**: BM25 (`rank_bm25`) per `(tenant_id, event_id, domain)`
- **LLM**: `LLMService` (HuggingFace Inference API)
  - Model: `meta-llama/Llama-4-Maverick-17B-128E-Instruct`
  - Configurable via environment
  - Prompt strictly restricts answers to provided context only

Multi-tenant isolation is enforced at:
- ORM level (`DocumentChunk`, `ChatSession`, `ChatMessage`, `RetrievalLog` all carry `tenant_id` and `event_id`)
- Retrieval level (index key = `(tenant_id, event_id, domain)`)

---

### 2. API Endpoints

All endpoints are rooted under `/chat/`.

- **POST** `/chat/query`
  - **Input (JSON)**:
    - `user_id` (string)
    - `tenant_id` (string)
    - `event_id` (string)
    - `query` (string)
    - `session_id` (string)
  - **Behavior**:
    1. **Level 1 – Routing**: detect domain (schedule/sessions/speakers/venue/policies/faq)
    2. **Level 2 – Retrieval**: hybrid RAG within that domain, scoped by `tenant_id` + `event_id`
    3. Generate answer via LLM, with strict instructions:
       - Only use provided context
       - If answer missing → `"I don't have that information for this event."`
    4. Persist user + assistant messages and retrieval log
  - **Output (JSON)**:
    - `answer` (string)
    - `confidence` (float 0–1, heuristic)
    - `source_type` (`session` / `speaker` / `faq` / `venue` / `policy` / `other`)

- **GET** `/chat/history`
  - **Query params**:
    - `user_id`
    - `tenant_id`
    - `event_id`
    - `session_id`
  - **Output**: chronological array of messages:
    - `[{ "id", "role", "content", "created_at" }, ...]`

- **GET** `/chat/health`
  - **Output**:
    - `vector_db_status`: `"ok"` / `"degraded"`
    - `embedding_status`: `"configured"` / `"missing"`
    - `llm_status`: `"configured"` / `"missing"`

---

### 3. Environment Configuration

Create a `.env` file in `RAG/` (same folder as `manage.py`), for example:

```bash
DJANGO_SECRET_KEY=replace-me
DJANGO_DEBUG=true

# RAG configuration (optional overrides)
RAG_DATA_ROOT=./data
RAG_VECTOR_BACKEND=faiss
EMBEDDING_MODEL_PROVIDER=google
EMBEDDING_MODEL_NAME=models/text-embedding-004
LLM_PROVIDER=huggingface
LLM_MODEL_ID=meta-llama/Llama-4-Maverick-17B-128E-Instruct

# External APIs
GOOGLE_API_KEY=your-google-genai-key
HF_API_TOKEN=your-huggingface-token
```

If `GOOGLE_API_KEY` or `HF_API_TOKEN` are missing:
- Retrieval still runs (BM25 fallback), but
- `embedding_status` / `llm_status` will be `"missing"` in `/chat/health`
- `/chat/query` will gracefully fall back to `"I don't have that information for this event."`

---

### 4. Running Locally

From the `RAG` directory:

```bash
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver 0.0.0.0:8000
```

Test endpoints (example with `curl`):

```bash
# Health
curl "http://localhost:8000/chat/health"

# Query (replace values as needed)
curl -X POST "http://localhost:8000/chat/query" ^
  -H "Content-Type: application/json" ^
  -d "{
    \"user_id\": \"user-123\",
    \"tenant_id\": \"tenant-1\",
    \"event_id\": \"event-1\",
    \"query\": \"Where is Hall B?\",
    \"session_id\": \"sess-abc\"
  }"
```

---

### 5. Adding Event Data (RAG Ingestion)

For this F14-only service, ingestion is intentionally simple and DB-driven:

1. **Create `DocumentChunk` rows** for your event:
   - You can use the Django admin, shell, or a custom management command.
   - Example (Django shell):

```python
from chatbot.models import DocumentChunk

tenant_id = "tenant-1"
event_id = "event-1"

DocumentChunk.objects.create(
    tenant_id=tenant_id,
    event_id=event_id,
    document_type="venue",
    section="Halls overview",
    source_filename="venue_overview.md",
    content="Hall B is on the 2nd floor, east wing, next to Hall A.",
)

DocumentChunk.objects.create(
    tenant_id=tenant_id,
    event_id=event_id,
    document_type="sessions",
    section="Keynote",
    source_id="session-keynote-1",
    content="The keynote 'Future of AI' is on Day 1 at 9:00 AM in the Main Auditorium with Dr. Sarah Chen.",
)

DocumentChunk.objects.create(
    tenant_id=tenant_id,
    event_id=event_id,
    document_type="speakers",
    section="Speaker bio",
    source_id="speaker-sarah-chen",
    content="Dr. Sarah Chen is an AI researcher speaking about the future of AI.",
)
```

2. **Document types to use** (for Level 1 routing):
   - `schedule` / `sessions`: session schedules, session descriptions
   - `speakers`: speaker bios, talk associations
   - `venue`: halls, floors, navigation, facilities
   - `policies`: event rules, code of conduct, refund policies
   - `faq`: general FAQs for the event
   - `other`: fallback, not directly targeted by router

3. **File-based ingestion (optional)**:
   - You can create a management command that:
     - Walks `RAG_DATA_ROOT/{tenant_id}/{event_id}/`
     - Parses `.txt`/`.md` files and splits them into smaller chunks
     - Derives `document_type` from folder name (e.g. `sessions/`, `venue/`, `faq/`)
     - Creates `DocumentChunk` entries
   - PDF ingestion is intentionally left out of this minimal implementation to avoid extra heavy dependencies; you can add `pypdf` or similar if needed.

**Chunking Guidance**:
- Aim for ~300–800 characters per chunk
- Ensure each chunk contains self-contained, answerable facts
- Always set:
  - `tenant_id`
  - `event_id`
  - `document_type`
  - `section` (short, human-readable label)

---

### 6. Retrieval & Safety Guarantees

- **Multi-tenant isolation**:
  - All retrieval keys are `(tenant_id, event_id, domain)`
  - No index ever mixes chunks across tenants or events
  - ORM filters always include `tenant_id` and `event_id`

- **No internet / global knowledge**:
  - LLM prompt explicitly forbids outside knowledge
  - If context does not contain the answer, the model is instructed to say:
    - `"I don't have that information for this event."`

- **Explainable retrieval**:
  - Each query logs:
    - Routed domain
    - Top chunks with:
      - `document_type`
      - `section`
      - RRF score
      - Vector similarity score
      - BM25 score
  - Logs are in `RetrievalLog` and via Python structured logging (logger name: `chatbot`)

---

### 7. Extensibility Notes

The service is designed to be extended later without breaking F14:
- **Voice input**: can call `/chat/query` from a voice-enabled frontend.
- **Multilingual support**:
  - Frontend can translate questions/answers around the existing API.
  - Additional embeddings/LLMs can be wired via `EmbeddingService` / `LLMService`.
- **Analytics dashboard**:
  - Use `RetrievalLog` and `ChatMessage` to derive:
    - Top queries
    - Unanswered questions (where answer is the fallback string)
    - Domain distribution (sessions vs venue vs faq, etc.)

This README covers only **F14: Event Chatbot** and does not define or implement any other platform features.

