# Machine Learning Architecture & Components

## Overview

Autobiz uses a sophisticated multi-layered AI system combining CrewAI agent orchestration with FAISS-based retrieval-augmented generation (RAG). This document provides comprehensive technical details about all ML components.

---

## 1. Core ML Components

### 1.1 CrewAI - Agent Orchestration Framework

**What it is:** CrewAI is a multi-agent framework that allows multiple specialized AI agents to collaborate on complex tasks with role-based behavior and hierarchical decision-making.

**How it works in Autobiz:**
- 5 specialized agents (CEO, Marketing, Sales, Finance, Operations)
- Each agent has distinct role, goal, backstory (persona)
- Agents can use specialized tools (revenue_projection, send_email)
- Sequential task execution through Crew object with Process control
- CEO agent can delegate to other agents for complex analysis

**Key Files:**
- `/backend/services/crew.py` - Agent definitions, LLM configuration, task execution
- `/backend/routers/agents.py` - REST API endpoints for agent operations

**Models Used:**
- Primary: `groq/llama-3.3-70b-versatile` (Groq API)
- Alternatives: 
  - `groq/llama-3.1-8b-instant` (faster, smaller)
  - `groq/mixtral-8x7b-32768` (mixture of experts)
  - `groq/gemma2-9b-it` (instruction-tuned)

**Agent Specialization:**

| Agent | Role | Goal | Tools | Default Status |
|-------|------|------|-------|-----------------|
| CEO | Chief Executive Officer | Strategic coordination & synthesis | revenue_projection | active |
| Marketing | Marketing Manager | Campaign design & ROI optimization | none | idle |
| Sales | Sales Director | Pipeline conversion & revenue growth | send_email | idle |
| Finance | Chief Financial Officer | Cash flow monitoring & projections | revenue_projection | idle |
| Operations | Operations Manager | Efficiency & workflow optimization | none | active |

---

### 1.2 FAISS - Vector Database for Semantic Search

**What it is:** Facebook AI Similarity Search (FAISS) is a library for efficient similarity search and clustering of dense vectors. Used here for semantic search over business knowledge base.

**How it works in Autobiz:**

```
Text Input → Embedding → FAISS IndexFlatIP → Similarity Search → Ranked Results
```

**Technical Architecture:**

| Component | Details |
|-----------|---------|
| Index Type | IndexFlatIP (Inner Product) |
| Embedding Dimension | 1536 dimensions |
| Embedding Method | Hash-based token bucketing (deterministic) |
| Distance Metric | Inner Product (cosine similarity with normalization) |
| Indexing Strategy | Tag-based filtering (agent/business/dataset tags) |
| Search Algorithm | Brute-force similarity + token overlap reranking |

**Key File:** `/backend/app/memory/faiss_store.py`

**Class Structure:**
```python
class MemorySystem:
    - dimension: 1536 (embedding size)
    - index: FAISS IndexFlatIP instance
    - metadata: list of indexed documents with tags
    - retrieve(): hybrid search with tag filtering
    - context_for_agent(): role-specific context retrieval
    - context_for_business(): business-specific context retrieval
    - add_memory(): dynamic memory addition at runtime
```

---

### 1.3 Hash-Based Embeddings (Deterministic Text Encoding)

**Why this approach:** Instead of using transformer models (which require GPU/external APIs), Autobiz uses deterministic hash-based embeddings for:
- ✅ No external dependencies
- ✅ Reproducible embeddings (same text = same vector)
- ✅ Fast computation
- ✅ Low memory footprint
- ✅ Works offline

**Algorithm:**

```python
def _embed_text(text: str) -> np.ndarray[1536]:
    1. Tokenize text → lowercase, extract alphanumeric sequences
    2. Normalize tokens → remove plural endings, standardize
    3. Create 1536-dimensional zero vector
    4. For each token:
       - Hash: SHA1(token) → 64-bit digest
       - Bucket: digest % 1536 → index 0-1535
       - Increment: vector[bucket] += 1.0
    5. L2 Normalize: vector / ||vector|| → unit vector
```

**Example:**
```
Input: "revenue optimization strategy"
Tokens: ["revenue", "optim", "strategi"]
SHA1("revenue") % 1536 = 247 → vector[247] += 1
SHA1("optim") % 1536 = 892 → vector[892] += 1
SHA1("strategi") % 1536 = 401 → vector[401] += 1
Result: 1536-dim sparse vector with 3 non-zero entries (normalized)
```

---

### 1.4 RAG System (Retrieval Augmented Generation)

**What it is:** RAG combines retrieval (FAISS) with generation (LLM) to provide accurate, context-grounded responses.

**Retrieval Phase:**
1. Query comes in from agent
2. FAISS retrieves top-k semantically similar documents
3. Tag-based filtering narrows to agent/business scope
4. Results ranked by composite score

**Composite Scoring Formula:**
```
rank_score = (0.65 × vector_similarity) + (0.35 × token_overlap_bonus)

Where:
- vector_similarity: FAISS inner product (0.0-1.0)
- token_overlap_bonus: intersection(query_tokens, doc_tokens) × 0.35
```

**Generation Phase:**
1. Top-k results formatted as context block
2. Context injected into agent prompt
3. LLM generates response grounded in context
4. Response includes references to sources

**Key Files:**
- `/backend/app/memory/faiss_store.py` - FAISS index management
- `/backend/services/crew.py` - Context composition (`_compose_task_prompt`)
- `/backend/data/curated_rag_corpus.json` - Static knowledge base

**Sample RAG Context Injection:**
```
You are the CEO for AutoBiz...

Retrieved project context:
- Revenue Analysis: Current monthly revenue is $100K with 15% growth trajectory
- Market Trends: SaaS market growing 25% YoY in automation space
- Competitor Analysis: 3 main competitors, differentiation through AI

Task: Analyze growth potential for next quarter
```

---

### 1.5 Business-Specific Data Isolation

**Tag-Based Filtering System:**

Each memory entry has tags:
```python
tags = [
    "all",                    # Global scope
    "business-{business_id}", # Business-specific
    "agent-role",            # Agent specialization
    "dataset-{dataset_id}",  # Source dataset
    "source-type",           # Data classification
]
```

**Business-Specific RAG Retrieval:**
```python
def context_for_business(business_id: int, query: str) -> str:
    business_tags = {f"business-{business_id}", "all"}
    results = retrieve(query, tags=business_tags)  # Only returns tagged entriesreturn format_context(results)
```

**Multi-Tenant Benefits:**
- ✅ Complete data isolation per business
- ✅ No cross-contamination of business data
- ✅ Efficient filtering in FAISS
- ✅ Supports unlimited businesses

---

## 2. LLM Configuration

### 2.1 Groq API Integration

**Provider:** Groq (groq.com)
- Fast inference using Groq LPU (Language Processing Unit)
- Lower latency than traditional GPU/CPU providers
- Free tier: ~30 requests/min
- Official support for CrewAI

**Authentication:**
```env
GROQ_API_KEY=gsk_xxxxxxxxxxxxx
```

**API Endpoints Used:**
- `Messages API` - CrewAI uses this internally
- Models available via `groq/model-name` prefix

### 2.2 Temperature & Sampling

**Configuration:**
```python
DEFAULT_TEMPERATURE = 0.7  # Balanced creativity/consistency
DEFAULT_MODEL = "groq/llama-3.3-70b-versatile"
```

**Temperature Scale:**
- 0.0 = Deterministic (always same response)
- 0.7 = Balanced (creative but consistent)
- 1.0 = Maximum variability
- 2.0 = Highly random

**Autobiography tuning:** 0.7 chosen for business analysis (needs consistency + insight diversity)

---

## 3. Agent Execution Flow

### 3.1 Single Agent Task Execution

```
Call: run_agent_task(agent_id="ceo_agent", task_input="Analyze Q1 performance")

Flow:
1. Load agent definition from AGENT_DEFINITIONS
2. Get agent-specific tools (revenue_projection, etc.)
3. Build LLM object with Groq credentials
4. Create CrewAI Agent with role/goal/backstory
5. Compose task prompt with RAG context:
   - Retrieve relevant documents from FAISS
   - Filter by agent-specific tags
   - Inject context into prompt
6. Create Task with formatted prompt
7. Create Crew(agents=[agent], tasks=[task])
8. Call crew.kickoff() → LLM execution
9. Log execution with structured_logging
10. Return result_text
```

### 3.2 Multi-Agent Crew Execution

```
Call: run_full_crew(task_input="Develop growth strategy")

Flow:
1. Create all 5 agents in parallel
2. Create 5 tasks (one per agent) with RAG context
3. Add CEO task last (synthesizes all outputs)
4. Create Crew with all 5 agents + Process.sequential
5. crew.kickoff() → Sequential execution:
   - Marketing → Sales → Finance → Operations → CEO (synthesis)
   - Each agent sees full task description
   - CEO receives outputs from other agents
6. Return CEO's synthesized response
```

**Execution Time:** ~60-90 seconds (5 LLM calls × ~12-18s each)

---

## 4. ML Pipeline Integration

### 4.1 Request → Response Pipeline

```
HTTP Request
    ↓
[API Router: /agents/{agent_id}/execute]
    ↓
Validate auth token
    ↓
Extract task input
    ↓
[Start Execution Context] (trace_id, business_id)
    ↓
[Log: agent_execution_start]
    ↓
[RAG Retrieval]
  ├─ FAISS index search
  ├─ Tag-based filtering
  └─ Log: rag_retrieval
    ↓
[CrewAI Agent Execution]
  ├─ Build LLM (Groq)
  ├─ Build Agent (role, goal, backstory)
  ├─ Build Task (prompt with context)
  ├─ Run crew.kickoff()
  └─ Log: tool_calls (if any)
    ↓
[Response Formatting]
  ├─ Extract response text
  ├─ Parse insights
  ├─ Build AgentResponse structure
  └─ Log: agent_response
    ↓
HTTP Response (AgentResponse.to_json())
```

### 4.2 Performance Metrics Collected

For each execution:
- ✅ `trace_id` - Unique request identifier
- ✅ `execution_time_ms` - Total time head-to-end
- ✅ `tokens_estimated` - Groq API tokens used (approximate)
- ✅ `vectordb_queries` - FAISS retrievals performed
- ✅ `cache_hit` - Whether result came from cache
- ✅ `response_confidence` - Model's confidence (0.0-1.0)
- ✅ `completeness` - Whether response fully addressed query (0.0-1.0)

---

## 5. Knowledge Base Management

### 5.1 Static Corpus

**File:** `/backend/data/curated_rag_corpus.json`

Format:
```json
[
  {
    "id": "unique_source_id",
    "title": "Document Title",
    "content": "Full text content...",
    "tags": ["marketing", "growth", "strategy"]
  }
]
```

**Loaded At:** Backend startup (`app.startup_event`)

### 5.2 Dynamic Memory (Datasets)

**Feature:** Business datasets route (`/api/datasets`)

```
Create Dataset
    ↓
Parse items (title, content, category, tags)
    ↓
For each item:
  - Embed with hash-based embeddings
  - Add to FAISS index
  - Tag with business_id and dataset_id
  - Store metadata
```

**Schema:** `/backend/app/models/models.py` → `BusinessDataset` model

---

## 6. System Architecture Diagram

```
┌─────────────────────────────────────────────────────────┐
│                     Frontend (Next.js)                  │
│  ├─ Chat Interface (/chat)                             │
│  ├─ Agent Team (/agents)                               │
│  ├─ Datasets (/datasets)                               │
│  └─ Reports (/reports)                                 │
└──────────────────────┬──────────────────────────────────┘
                       │ API Calls
                       ↓
┌─────────────────────────────────────────────────────────┐
│              Backend API (FastAPI)                      │
│  ├─ /api/agents                                        │
│  ├─ /api/datasets                                      │
│  ├─ /api/chat                                          │
│  └─ /api/reports                                       │
└──────────────────────┬──────────────────────────────────┘
                       │
           ┌───────────┼───────────┐
           ↓           ↓           ↓
    ┌────────────┐ ┌─────────┐ ┌─────────────┐
    │  CrewAI    │ │  FAISS  │ │ PostgreSQL/ │
    │  Agents    │ │  Index  │ │   SQLite    │
    │            │ │ (1536D) │ │             │
    │ - CEO      │ │         │ │ Models:     │
    │ - Marketing│ │ Corpus: │ │ - User      │
    │ - Sales    │ │ +Dataset│ │ - Business  │
    │ - Finance  │ │         │ │ - Dataset   │
    │ - Ops      │ │ Tag     │ │             │
    │            │ │ Filter: │ │ Logging:    │
    │ LLM: Groq  │ │ Agent   │ │ - Structured│
    │            │ │ Business│ │ - Responses │
    └────────────┘ │ Dataset │ └─────────────┘
                   └─────────┘
```

---

## 7. Validation & Testing

### 7.1 CrewAI Health Checks

**Endpoint:** `GET /api/agents/diagnostics`

Returns:
```json
{
  "groq_key_set": true,
  "crewai_version": "0.10.x",
  "agents_registered": 5,
  "provider": "groq",
  "model": "groq/llama-3.3-70b-versatile"
}
```

### 7.2 Running Tests

**Smoke Test:**
```bash
cd backend
python smoke_test.py
```

Tests:
- ✓ Backend health check
- ✓ Authentication flow
- ✓ Agent execution
- ✓ RAG retrieval
- ✓ Dataset creation
- ✓ Report generation

### 7.3 Manual Testing

**Single Agent:**
```bash
curl -X POST http://localhost:8000/api/agents/ceo_agent/execute \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{"input": "What is our revenue growth strategy?"}'
```

**Full Crew:**
```bash
curl -X POST http://localhost:8000/api/agents/crew/execute \
  -H "Authorization: Bearer {token}" \
  -H "Content-Type: application/json" \
  -d '{"input": "Analyze market opportunity"}'
```

---

## 8. Logging & Observability

### 8.1 Structured Logging

**Module:** `services/structured_logging.py`

Logs all operations with:
- Trace IDs for request tracing
- Timestamps and execution times
- Token counts and performance metrics
- Error information with stack traces
- Business/user context

**Log File:** `/backend/data/structured_logs.jsonl`

### 8.2 Agent Logs

**File:** `/backend/data/agent_logs.json`

Updated by `append_agent_log()` function

---

## 9. Performance Characteristics

### Execution Latency

| Operation | Latency | Notes |
|-----------|---------|-------|
| Single agent task | 12-18s | 1 LLM call |
| Full crew (5 agents) | 60-90s | Sequential execution |
| FAISS retrieval | 50-200ms | In-memory search |
| Business dataset indexing | 100-500ms | Per dataset |

### Resource Usage

- **Memory:** ~200MB (FAISS index + corpus)
- **Model:** 70B parameters (Groq remote)
- **API Calls:** One per agent task (~3-5K tokens/call)
- **Storage:** ~10MB (logs + data)

---

## 10. Future ML Enhancements

Potential improvements:

1. **Fine-tuning:** Train custom models on business-specific data
2. **Multi-turn conversations:** Support context across multiple queries
3. **Real-time feedback:** User feedback to improve rankings
4. **Semantic caching:** Cache similar query results
5. **Agent specialization:** Different models per agent role
6. **Chain-of-thought:** Explicit reasoning steps in responses
7. **Uncertainty quantification:** Confidence scores per claim

---

## 11. Troubleshooting

### CrewAI Not Working

**Symptoms:** `CREW_IMPORT_ERROR` in `/api/agents/diagnostics`

**Check:**
1. `GROQ_API_KEY` set in `.env`
2. CrewAI installed: `pip list | grep crewai`
3. Groq API access: Visit console.groq.com
4. Network connectivity to api.groq.com

### FAISS Errors

**Symptoms:** Vector dimension mismatch or index corruption

**Fix:**
1. Delete `/backend/data/faiss_index.*` files
2. Restart backend (will rebuild index)
3. Check corpus file exists: `/backend/data/curated_rag_corpus.json`

### Low Quality Responses

**Debug steps:**
1. Check RAG context: Verify FAISS finds relevant docs
2. Check tags: Ensure business dataset tagging correct
3. Check prompt: Review `_compose_task_prompt()`
4. Increase temperature slightly (0.7 → 0.8)

---

**Last Updated:** April 18, 2026
**Version:** 1.0
**Author:** AutoBiz AI Team
