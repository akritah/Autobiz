# Technical Documentation: RAG System & Memory Architecture

## Overview

This document explains the complete RAG (Retrieval-Augmented Generation) system architecture and how business datasets are integrated for AI decision-making.

---

## RAG System Architecture

### Components

```
┌─────────────────────────────────────────────┐
│        FAISS Vector Store (In-Memory)       │
│  - IndexFlatIP (1536 dimensions)            │
│  - Inner Product similarity scoring         │
│  - ~25K entries per business min capacity   │
└──────────────────┬──────────────────────────┘
                   │
         ┌─────────┴──────────┐
         │                    │
    ┌────▼─────┐      ┌──────▼────┐
    │  Core    │      │ Business  │
    │  Knowledge│     │ Datasets  │
    │  (Static) │     │ (Dynamic) │
    └────┬─────┘      └──────┬────┘
         │                   │
    ┌────▼───────────────────▼─────┐
    │      Memory Metadata          │
    │  - Tags (agent, business ID)  │
    │  - Title & Content            │
    │  - Source & Type              │
    │  - Timestamp                  │
    └────┬──────────────────────────┘
         │
         │ Filtered by Tags
         │
    ┌────▼──────────┐
    │  Agent Query  │
    │  + Context    │
    └────┬──────────┘
         │
    ┌────▼──────────────────┐
    │  CrewAI Agents        │
    │  - CEO, Marketing     │
    │  - Sales, Finance     │
    │  - Operations         │
    └───────────────────────┘
```

---

## FAISS Implementation Details

### Vector Store Initialization

**File**: `/backend/app/memory/faiss_store.py`

```python
class MemorySystem:
    def __init__(self):
        self.dimension = 1536  # Vector dimension
        self.index = faiss.IndexFlatIP(self.dimension)  # Inner Product
        self.metadata: list[dict] = []  # Metadata store
```

### Why FAISS?

- **IndexFlatIP**: Flat index with Inner Product (cosine similarity)
- **No Training**: Works immediately without pre-training
- **Fast Retrieval**: 5-50ms for typical queries
- **Scalable**: Handles 10K+ vectors efficiently

### Embedding Strategy

**Hash-Based Tokenization** (Not Neural Embeddings)

```python
def _embed_text(self, text: str) -> np.ndarray:
    """Convert text to 1536-dim vector via hash bucketing"""
    vector = np.zeros(self.dimension, dtype="float32")
    tokens = self._tokenize(text)  # Normalize tokens
    
    for token in tokens:
        # Hash token to bucket index
        digest = hashlib.sha1(token.encode()).digest()
        bucket = int.from_bytes(digest[:8], 'big') % self.dimension
        vector[bucket] += 1.0  # Count token in bucket
    
    return self._normalize_vector(vector)  # L2 normalize
```

**Advantages**:
- ✅ Deterministic (same input = same embedding)
- ✅ No API calls needed
- ✅ Fast computation
- ✅ Works offline

**Trade-off**:
- Simpler semantic understanding than neural embeddings
- But suitable for business context retrieval

---

## Tag-Based Filtering System

### Agent-Specific Tags

```python
AGENT_TAGS: dict[str, set[str]] = {
    "ceo_agent": {"all", "ceo"},
    "marketing_agent": {"all", "marketing"},
    "sales_agent": {"all", "sales"},
    "finance_agent": {"all", "finance"},
    "operations_agent": {"all", "operations"},
}
```

Each agent only sees data tagged for its role.

### Business-Specific Tags

```python
# When dataset created for business_id=1
tags = ["business-1", "performance", "Q4_2024"]

# When agent queries
requested_tags = {"all", "ceo", "business-1"}

# Retrieval filters to matching entries
```

### Tag Matching Logic

```python
def _match_tags(self, candidate_tags: list[str], 
                requested_tags: set[str]) -> bool:
    if not requested_tags:
        return True  # No filter = match all
    # At least one tag must overlap
    return bool(set(candidate_tags) & requested_tags)
```

---

## Dataset Loading Flow

### Startup (Cold Load)

```
1. FastAPI starts (main.py)
2. memory_system = MemorySystem() instantiated
3. __init__ calls refresh()
4. refresh() loads curated_rag_corpus.json
5. FAISS index built from corpus
6. System ready for queries
```

**File**: `/backend/data/curated_rag_corpus.json`

```json
[
  {
    "id": "project-overview",
    "title": "Project Overview",
    "content": "AutoBiz is an AI Business Manager...",
    "tags": ["all", "ceo"]
  }
]
```

### Runtime (Dynamic Load)

```
1. User uploads dataset via API
2. POST /api/datasets receives request
3. For each item:
   a. Generate item_id
   b. Add business tag: f"business-{id}"
   c. Add data_type tag
   d. Call memory_system.add_memory(content, metadata)
4. FAISS indexed item immediately available
5. Metadata stored for filtering
```

**Code**: `/backend/routers/datasets.py`

```python
@router.post("")
async def create_dataset(business_id: int, 
                        request: CreateDatasetRequest):
    # For each item in request
    for item in request.items:
        metadata = {
            "id": item_id,
            "title": item.title,
            "tags": [f"business-{business_id}", 
                    request.data_type, ...],
        }
        memory_system.add_memory(text=item.content, 
                                metadata=metadata)
```

---

## Query & Retrieval Process

### Agent Query Flow

```
User Query
    ↓
chat.py: POST /api/chat
    ↓
run_agent_task("ceo_agent", prompt)
    ↓
_compose_task_prompt() in crew.py
    ├─ Calls memory_system.context_for_agent()
    ├─ Passes agent_id for tag filtering
    └─ Gets relevant context
    ↓
Vector Search in FAISS
    ├─ Query text → _embed_text() → vector
    ├─ index.search(vector, k=limit)
    ├─ Returns top-k nearest vectors
    ├─ Filter by tags
    └─ Rank by composite score
    ↓
Context Formatting
    ├─ Format results as text
    ├─ Include: title, content, source
    └─ Pass to agent prompt
    ↓
Agent Response
    └─ LLM uses context for decision-making
```

### Composite Scoring

```python
def retrieve(self, query, k=5, tags=None):
    # 1. Vector similarity score from FAISS
    scores, indices = self.index.search(query_vector, k*3)
    
    # 2. Token overlap bonus
    for score, index in zip(scores, indices):
        entry_tokens = set(tokenize(entry['content']))
        query_tokens = set(tokenize(query))
        overlap = len(query_tokens & entry_tokens)
        
        # 3. Composite ranking
        composite_score = float(score) + (overlap * 0.35)
        
        results.append({**entry, 
                       "rank_score": composite_score})
    
    # 4. Sort by composite score
    results.sort(key=lambda x: x['rank_score'], 
                reverse=True)
    return results[:k]
```

**Scoring Factors**:
- 65%: Vector similarity (FAISS IndexFlatIP)
- 35%: Token overlap (keyword matching)

This hybrid approach balances semantic relevance with exact keyword matching.

---

## Memory Size & Limits

### Per-Business Capacity

| Metric | Value |
|--------|-------|
| Recommended Items | 1,000 - 10,000 |
| Max Practical Items | 100,000+ |
| Avg Item Size | 500-2,000 chars |
| Vector Dimension | 1536 |
| Retrieval Time | 5-50ms |

### Memory Usage

```
Estimated RAM per business:
- 1,000 items ≈ 40 MB
- 10,000 items ≈ 400 MB
- 100,000 items ≈ 4 GB
```

---

## Integration with CrewAI Agents

### Task Prompt Composition

**File**: `/backend/services/crew.py`

```python
def _compose_task_prompt(agent_id: str, role: str, 
                         task_input: str, perspective: str):
    # 1. Get business context
    context = memory_system.context_for_agent(
        agent_id, task_input
    )
    context_block = f"\n\n{context}" if context else ""
    
    # 2. Build prompt
    return (
        f"You are the {role}..{context_block}\n\n"
        f"Task request: {task_input}\n\n"
        f"Use the retrieved project context when relevant."
    )
```

### Example Prompt with Context

```
You are the CEO Agent (Strategic Overseer).

Retrieved project context:
- Product Revenue Distribution: "Product B: 40% of revenue, 
  highest margin product"
- Market Trends: "SaaS market growing 25% YoY"

Task request: Which product should we focus marketing budget on?

Perspective: Maximize revenue and market share

Use the retrieved project context when relevant.
```

---

## Data Flow Diagram

```
Frontend Dataset Upload
        ↓
POST /api/datasets
        ↓
validate & extract items
        ↓
for each item:
    ├─ Add business-id tag
    ├─ Append data_type tag
    ├─ tokenize content
    ├─ hash-embed to 1536-dim vector
    ├─ FAISS index.add(vector)
    └─ store metadata
        ↓
Ready for queries
        ↓
Agent asks question
        ↓
embed query (same hash method)
        ↓
FAISS search (top-k retrieval)
        ↓
filter by tags
        ↓
rank by composite score
        ↓
format as context
        ↓
pass to LLM with prompt
        ↓
LLM response with business context
```

---

## Configuration Files

### `.env` Settings

```dotenv
# Backend configuration in backend/.env
GROQ_API_KEY=<your_groq_key>      # LLM provider
SERPER_API_KEY=<your_serper_key>  # Web search
REDIS_URL=redis://localhost:6379/0  # Optional cache
```

### Dataset Corpus

**File**: `/backend/data/curated_rag_corpus.json`

Static knowledge loaded at startup. Add more system knowledge here for all agents to access.

---

## Monitoring & Debugging

### Check Memory Stats

```python
from app.memory.faiss_store import memory_system

# Get business stats
stats = memory_system.get_business_memory_stats(business_id=1)
print(f"Entries: {stats['total_entries']}")
print(f"Datasets: {stats['datasets']}")

# Check metadata
for entry in memory_system.metadata[:10]:
    print(f"{entry['title']} - {entry['tags']}")
```

### Test Retrieval

```python
# Direct memory query
results = memory_system.retrieve(
    query="product revenue",
    k=5,
    tags={"business-1", "all", "ceo"}
)

for result in results:
    print(f"Score: {result['rank_score']}")
    print(f"Title: {result['title']}")
    print(f"Content: {result['content'][:100]}...")
```

### API Health Check

```bash
curl http://localhost:8000/health
```

Expected response:
```json
{
  "status": "ok",
  "database": "ok",
  "redis": "ok"
}
```

---

## Future Enhancements

### Planned Improvements

1. **Neural Embeddings** (optional upgrade)
   - Replace hash-based with OpenAI embeddings
   - Better semantic understanding
   - Trade-off: API calls required

2. **Hybrid Search**
   - Combine semantic + BM25 keyword search
   - Better ranking on mixed queries

3. **Memory Persistence**
   - Save FAISS index to disk
   - Faster startup time
   - Optional: Enable for large deployments

4. **Vector Database Migration**
   - Evaluate Pinecone, Weaviate, Milvus
   - Better for production scale
   - Multi-tenant support

---

## References

- **FAISS Documentation**: https://github.com/facebookresearch/faiss
- **CrewAI**: https://github.com/joaomdmoura/crewAI
- **FastAPI**: https://fastapi.tiangolo.com/
- **Token Hashing**: Deterministic bucketing method

---

## Support

For issues or questions about the RAG system:

1. Check `/backend/app/memory/faiss_store.py` for core logic
2. Review `/backend/routers/datasets.py` for API implementation
3. Monitor backend logs for errors
4. Test via `/api/datasets/business/{id}/search` endpoint
