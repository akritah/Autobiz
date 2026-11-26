# Structured Logging & Response System Guide

## Overview

Autobiz now includes comprehensive structured logging and response formatting for all agent operations, RAG retrievals, and system events.

---

## 1. Structured Logging

### What Changed

Previously, logs were simple flat JSON entries. Now each log follows a strict schema with:
- **Trace IDs** for request tracing
- **Timestamps & execution metrics**
- **Structured metadata** (agent, task, action, status)
- **Performance data** (execution time, tokens, cache hits)
- **Error information** with stack traces

### Log Schema

```python
{
  "timestamp": "2026-04-18T10:30:45.123456+00:00",
  "trace_id": "550e8400-e29b-41d4-a716-446655440000",  # Unique request ID
  "log_level": "INFO",  # DEBUG, INFO, WARNING, ERROR, CRITICAL
  "log_type": "agent_execution",  # See LogType enum
  
  "agent_id": "ceo_agent",
  "task_id": "task-uuid",
  "action": "start|complete|error|tool_call",
  "status": "pending|executing|completed|failed",
  
  "input_text": "What is our revenue strategy?",
  "output_text": "Based on analysis, we should...",
  
  "metrics": {
    "execution_time_ms": 5432.1,
    "tokens_estimated": 450,
    "memory_impact_mb": 12.5,
    "cache_hit": false,
    "vectordb_queries": 1
  },
  
  "error_message": null,
  "error_type": null,
  "stack_trace": null,
  
  "context": {
    "trace_id": "550e8400-e29b-41d4-a716-446655440000",
    "session_id": "session-123",
    "business_id": 1,
    "user_id": "user@example.com",
    "parent_trace_id": null
  }
}
```

### Log Types

```python
LogType.AGENT_EXECUTION  # Agent task start/execution
LogType.AGENT_RESPONSE   # Successful agent response
LogType.RAG_RETRIEVAL    # Vector database search
LogType.TOOL_CALL        # CrewAI tool invocation
LogType.ERROR            # Error events
LogType.PERFORMANCE      # Performance metrics
LogType.SYSTEM           # System events
```

### Using Structured Logger

```python
from services.structured_logging import structured_logger

# Start execution context (creates trace ID)
context = structured_logger.start_execution_context(
    business_id=1,
    user_id="user@example.com",
    session_id="session-123"
)

# Log agent start
structured_logger.log_agent_execution_start(
    agent_id="ceo_agent",
    task_id="task-abc",
    input_text="Analyze revenue",
    context=context,
    additional_field="value"
)

# Log RAG retrieval
structured_logger.log_rag_retrieval(
    trace_id=context.trace_id,
    query="revenue growth",
    results_count=5,
    execution_time_ms=145.2,
    tags_used=["ceo_agent", "all"]
)

# Log successful response
structured_logger.log_agent_response(
    trace_id=context.trace_id,
    agent_id="ceo_agent",
    task_id="task-abc",
    output_text="Based on analysis...",
    execution_time_ms=5432.1,
    tokens_estimated=450
)

# Log error
structured_logger.log_error(
    trace_id=context.trace_id,
    agent_id="ceo_agent",
    task_id="task-abc",
    error_message="API rate limit exceeded",
    error_type="RateLimitError",
    stack_trace="Traceback ...",
    input_text="Original input"
)

# Retrieve logs by trace ID (request tracking)
trace_logs = structured_logger.get_trace_logs(context.trace_id)

# Retrieve logs by agent ID (agent monitoring)
agent_logs = structured_logger.get_agent_logs("ceo_agent", limit=50)
```

### Log Files

**Structured Logs:** `/backend/data/structured_logs.jsonl`
- JSONL format (one JSON per line)
- Queryable by jq
- Each line is independent log entry

**Legacy Logs:** `/backend/data/agent_logs.json`
- Flat structure (oldest to newest)
- Backwards compatible

---

## 2. Structured Response System

### What Changed

Agent responses now include rich metadata:
- Per-agent insights with confidence scores
- Categorized insights (recommendations, risks, metrics, etc.)
- RAG context metadata (sources, retrieval time)
- Performance metrics
- Action items with ownership/urgency

### Response Schema

```python
{
  "trace_id": "550e8400-e29b-41d4-a716-446655440000",
  "task_id": "task-uuid",
  "timestamp": "2026-04-18T10:30:45.123456+00:00",
  
  "status": "success|partial|failed|timeout",
  
  "agent_insights": [
    {
      "agent_id": "ceo_agent",
      "agent_role": "Chief Executive Officer",
      "agent_name": "CEO Agent",
      "executive_summary": "Based on analysis, we should...",
      
      "insights": [
        {
          "category": "recommendations",
          "title": "Market Expansion",
          "content": "Focus on EMEA region due to...",
          "priority": "high",
          "confidence": 0.95,
          "supporting_data": {"market_size": "$2.5B", "growth": "25%"}
        },
        {
          "category": "risks",
          "title": "Competitive Pressure",
          "content": "Competitor X launching similar...",
          "priority": "medium",
          "confidence": 0.82,
          "supporting_data": null
        }
      ],
      
      "tokens_used": 450,
      "execution_time_ms": 5432.1,
      "tools_used": ["revenue_projection"],
      "response_confidence": 0.85,
      "completeness": 1.0
    }
  ],
  
  "overall_summary": "Synthesized summary across agents",
  "key_decisions": [
    "Expand to 2 new markets",
    "Implement pricing optimization"
  ],
  
  "action_items": [
    {
      "action": "Research EMEA market opportunity",
      "owner": "CEO",
      "urgency": "high"
    },
    {
      "action": "Run competitive analysis",
      "owner": "Marketing",
      "urgency": "medium"
    }
  ],
  
  "rag_context": {
    "query": "What is our revenue strategy?",
    "results_retrieved": 5,
    "sources": ["curated_rag_corpus.json", "dataset-1"],
    "tags_used": ["ceo_agent", "all"],
    "retrieval_time_ms": 145.2
  },
  
  "metrics": {
    "total_execution_time_ms": 5432.1,
    "total_tokens_estimated": 450,
    "agents_executed": 1,
    "success_rate": 100.0
  },
  
  "errors": [],
  
  "model_config": {
    "model": "groq/llama-3.3-70b-versatile",
    "temperature": 0.7
  },
  
  "business_context": {
    "business_id": 1,
    "dataset_count": 3
  }
}
```

### Using Structured Response Builder

```python
from services.structured_response import StructuredResponseBuilder

# Create builder
builder = StructuredResponseBuilder(
    trace_id="trace-id",
    task_id="task-id"
)

# Build response incrementally
response = (builder
    # Add agent insight
    .add_agent_insight(
        agent_id="ceo_agent",
        agent_role="ceo",
        agent_name="CEO Agent",
        executive_summary="Summary text",
        response_confidence=0.85,
        tokens_used=450,
        execution_time_ms=5432.1
    )
    # Add insight sections to first agent
    .add_insight_section(
        agent_idx=0,  # First agent
        category="recommendations",
        title="Market Strategy",
        content="Focus on EMEA due to...",
        priority="high",
        confidence=0.95,
        supporting_data={"market": "EMEA", "size": "$2.5B"}
    )
    .add_insight_section(
        agent_idx=0,
        category="risks",
        title="Competitor Risk",
        content="Watch competitor X...",
        priority="medium",
        confidence=0.82
    )
    # Set summary
    .set_overall_summary("Overall strategic summary here")
    
    # Add decisions
    .add_key_decision("Expand to EMEA region")
    .add_key_decision("Implement pricing optimization")
    
    # Add action items
    .add_action_item("Research EMEA opportunity", "CEO", "high")
    .add_action_item("Run competitive analysis", "Marketing", "medium")
    
    # Add metrics
    .set_metrics(
        total_execution_time_ms=5432.1,
        total_tokens_estimated=450
    )
    
    # Add RAG context
    .set_rag_context(
        query="What is our revenue strategy?",
        results_retrieved=5,
        sources=["curated_rag_corpus.json"],
        tags_used=["ceo_agent", "all"],
        retrieval_time_ms=145.2
    )
    
    # Build final response
    .build()
)

# Convert to dictionary
response_dict = response.to_dict()

# Convert to JSON string
response_json = response.to_json()
```

---

## 3. Execution Tracing

### Request Flow with Traces

```
HTTP Request /api/agents/ceo_agent/execute
    │
    ├─ Create ExecutionContext (trace_id = UUID)
    │
    ├─ Log: agent_execution_start
    │   trace_id: "550e8400..."
    │   status: "executing"
    │
    ├─ RAG Retrieval
    │   ├─ FAISS search
    │   └─ Log: rag_retrieval
    │       trace_id: "550e8400..."
    │
    ├─ CrewAI Execution
    │   └─ LLM calls
    │
    ├─ Log: agent_response (or agent_error)
    │   trace_id: "550e8400..."
    │   status: "completed"
    │
    └─ HTTP Response
        └─ structured_response { trace_id, ... }
```

### Tracing a Request

```bash
# Frontend sends request with trace ID in response:
curl -X POST http://localhost:8000/api/agents/ceo_agent/execute \
  -H "Content-Type: application/json" \
  -d '{"input": "Analyze revenue"}'

# Response includes trace_id:
{
  "trace_id": "550e8400-e29b-41d4-a716-446655440000",
  "status": "completed",
  ...
}

# Query all logs for this trace:
grep '550e8400-e29b-41d4-a716-446655440000' /backend/data/structured_logs.jsonl | jq

# Output (multiple entries in order):
# 1. agent_execution_start (input, context)
# 2. rag_retrieval (vector search)
# 3. agent_response (output, metrics)
```

---

## 4. Querying Logs

### Using jq (Command Line)

```bash
# Get all logs for an agent
grep '"ceo_agent"' /backend/data/structured_logs.jsonl | jq

# Get only errors
grep '"log_level":"ERROR"' /backend/data/structured_logs.jsonl | jq

# Get execution times by agent
grep '"agent_execution_start"' /backend/data/structured_logs.jsonl | \
  jq 'select(.agent_id=="ceo_agent") | .metrics.execution_time_ms'

# Get recent 10 logs
tail -10 /backend/data/structured_logs.jsonl | jq

# Filter by date
grep '"timestamp":"2026-04-18' /backend/data/structured_logs.jsonl | jq

# Count errors by type
grep '"error"' /backend/data/structured_logs.jsonl | \
  jq -s 'group_by(.error_type) | map({type: .[0].error_type, count: length})'
```

### Using Python

```python
from services.structured_logging import structured_logger

# Get logs for a trace
trace_logs = structured_logger.get_trace_logs("550e8400...")

# Get agent logs with limit
agent_logs = structured_logger.get_agent_logs("ceo_agent", limit=50)

# Filter operations
for log in trace_logs:
    if log["log_type"] == "agent_response":
        print(f"Response time: {log['metrics']['execution_time_ms']}ms")
        print(f"Tokens: {log['metrics']['tokens_estimated']}")
```

---

## 5. Performance Monitoring

### Key Metrics to Track

```python
# From metrics object
{
  "execution_time_ms": 5432.1,      # Total time
  "tokens_estimated": 450,           # API token usage
  "memory_impact_mb": 12.5,          # RAM impact
  "cache_hit": false,                # Did we cache this?
  "vectordb_queries": 1              # FAISS searches
}
```

### Analysis Examples

```python
# Average execution time for CEO agent
logs = structured_logger.get_agent_logs("ceo_agent")
times = [log["metrics"]["execution_time_ms"] 
         for log in logs if log.get("metrics")]
avg_time = sum(times) / len(times) if times else 0
print(f"Average CEO execution: {avg_time:.1f}ms")

# Token usage distribution
tokens = [log["metrics"]["tokens_estimated"] 
          for log in logs if log.get("metrics")]
print(f"Min tokens: {min(tokens)}, Max: {max(tokens)}")

# Error rate
all_logs = [log for log in logs]
errors = [log for log in all_logs if log["status"] == "failed"]
error_rate = len(errors) / len(all_logs) * 100
print(f"Error rate: {error_rate:.1f}%")
```

---

## 6. Integration with Frontend

### Frontend Updates Needed

The API response now includes both:

```python
{
  "result": "Text response...",  # Backwards compatible
  "structured_response": {       # New structured format
    "trace_id": "550e8400...",
    "status": "success",
    "agent_insights": [...],
    "key_decisions": [...],
    "action_items": [...]
  }
}
```

**Frontend can now:**
- Display action items with ownership
- Show confidence scores on recommendations
- Link back to sources (RAG context)
- Track which agent provided which insight
- Monitor performance metrics

---

## 7. Troubleshooting

### Missing trace_id in logs

**Problem:** Logs don't have trace_id

**Solution:** Ensure ExecutionContext is passed to all log methods:
```python
context = structured_logger.start_execution_context(...)
structured_logger.log_agent_execution_start(..., context=context)
```

### Can't find specific request logs

**Solution:** Use trace_id from response:
```
curl ... | jq '.trace_id'
grep 'TRACE_ID_HERE' /backend/data/structured_logs.jsonl | jq
```

### Logs file growing too large

**Solution:** Archive old logs
```bash
# Keep last 1000 lines, move rest to archive
tail -1000 /backend/data/structured_logs.jsonl > \
  /backend/data/structured_logs.jsonl.new
mv /backend/data/structured_logs.jsonl.new /backend/data/structured_logs.jsonl
```

---

## 8. Best Practices

1. ✅ **Always create execution context** at request start
2. ✅ **Pass context to all log methods** for request tracing
3. ✅ **Log RAG retrievals** to measure search effectiveness
4. ✅ **Include supporting_data** in insights for transparency
5. ✅ **Set confidence scores** based on response quality
6. ✅ **Track execution time** for performance monitoring
7. ✅ **Use appropriate log levels** (DEBUG < INFO < WARNING < ERROR)
8. ✅ **Include business_id** in context for multi-tenant queries

---

**Last Updated:** April 18, 2026
**Version:** 1.0
