"""
Structured Response Schemas for Agent Outputs

Provides validated, consistent response formats for all agent operations
including metadata, performance metrics, and structured insights.
"""

from dataclasses import dataclass, field, asdict
from datetime import datetime, timezone
from typing import Any, Optional, List
from enum import Enum
import json

class ResponseStatus(str, Enum):
    """Status of agent response."""
    SUCCESS = "success"
    PARTIAL = "partial"  # Some agents succeeded, some failed
    FAILED = "failed"
    TIMEOUT = "timeout"

class AgentRole(str, Enum):
    """Available agent roles."""
    CEO = "ceo_agent"
    MARKETING = "marketing_agent"
    SALES = "sales_agent"
    FINANCE = "finance_agent"
    OPERATIONS = "operations_agent"

@dataclass
class InsightSection:
    """Structured insight from agent response."""
    category: str  # "recommendations", "risks", "opportunities", "metrics", etc.
    title: str
    content: str
    priority: str = "medium"  # high, medium, low
    confidence: float = 0.8  # 0.0-1.0
    supporting_data: Optional[dict[str, Any]] = None

@dataclass
class AgentInsight:
    """Individual agent's structured insight."""
    agent_id: str
    agent_role: str
    agent_name: str
    
    # Core response
    executive_summary: str
    insights: List[InsightSection] = field(default_factory=list)
    
    # Metadata
    tokens_used: int = 0
    execution_time_ms: float = 0.0
    tools_used: List[str] = field(default_factory=list)
    
    # Performance & quality
    response_confidence: float = 0.85
    completeness: float = 1.0  # 0.0-1.0
    
    # Tracking
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    trace_id: str = ""

@dataclass
class RAGContext:
    """Metadata about RAG context used in response."""
    query: str
    results_retrieved: int
    sources: List[str] = field(default_factory=list)
    tags_used: List[str] = field(default_factory=list)
    retrieval_time_ms: float = 0.0
    
    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

@dataclass
class AgentResponse:
    """Complete structured response from agent execution."""
    
    # Identification
    trace_id: str
    task_id: str
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    
    # Response content
    status: ResponseStatus = ResponseStatus.SUCCESS
    agent_insights: List[AgentInsight] = field(default_factory=list)
    
    # Aggregated data
    overall_summary: str = ""
    key_decisions: List[str] = field(default_factory=list)
    action_items: List[dict[str, str]] = field(default_factory=list)  # {"action": "", "owner": "", "urgency": "high/medium/low"}
    
    # RAG & Context
    rag_context: Optional[RAGContext] = None
    
    # Performance metrics
    total_execution_time_ms: float = 0.0
    total_tokens_estimated: int = 0
    
    # Error handling
    errors: List[dict[str, str]] = field(default_factory=list)  # [{"agent_id": "", "error": "", "type": ""}]
    
    # Metadata
    model_used: str = "groq/llama-3.3-70b-versatile"
    temperature: float = 0.7
    business_context: Optional[dict[str, Any]] = None

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary with proper serialization."""
        result = {
            "trace_id": self.trace_id,
            "task_id": self.task_id,
            "timestamp": self.timestamp,
            "status": self.status.value,
            "agent_insights": [
                {
                    "agent_id": insight.agent_id,
                    "agent_role": insight.agent_role,
                    "agent_name": insight.agent_name,
                    "executive_summary": insight.executive_summary,
                    "insights": [
                        {
                            "category": s.category,
                            "title": s.title,
                            "content": s.content,
                            "priority": s.priority,
                            "confidence": s.confidence,
                            "supporting_data": s.supporting_data,
                        }
                        for s in insight.insights
                    ],
                    "tokens_used": insight.tokens_used,
                    "execution_time_ms": insight.execution_time_ms,
                    "tools_used": insight.tools_used,
                    "response_confidence": insight.response_confidence,
                    "completeness": insight.completeness,
                    "trace_id": insight.trace_id,
                }
                for insight in self.agent_insights
            ],
            "overall_summary": self.overall_summary,
            "key_decisions": self.key_decisions,
            "action_items": self.action_items,
            "rag_context": self.rag_context.to_dict() if self.rag_context else None,
            "metrics": {
                "total_execution_time_ms": self.total_execution_time_ms,
                "total_tokens_estimated": self.total_tokens_estimated,
                "agents_executed": len(self.agent_insights),
                "success_rate": (
                    len([e for e in self.agent_insights]) / len(self.agent_insights) * 100
                    if self.agent_insights else 0
                ),
            },
            "errors": self.errors,
            "model_config": {
                "model": self.model_used,
                "temperature": self.temperature,
            },
            "business_context": self.business_context,
        }
        return result

    def to_json(self) -> str:
        """Convert to JSON string."""
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=2)

class StructuredResponseBuilder:
    """Builder pattern for constructing structured responses."""
    
    def __init__(self, trace_id: str, task_id: str):
        self.response = AgentResponse(trace_id=trace_id, task_id=task_id)
    
    def add_agent_insight(self, agent_id: str, agent_role: str, agent_name: str,
                         executive_summary: str, response_confidence: float = 0.85,
                         tokens_used: int = 0, execution_time_ms: float = 0.0,
                         trace_id: str = "") -> "StructuredResponseBuilder":
        """Add an agent's insight to the response."""
        insight = AgentInsight(
            agent_id=agent_id,
            agent_role=agent_role,
            agent_name=agent_name,
            executive_summary=executive_summary,
            response_confidence=response_confidence,
            tokens_used=tokens_used,
            execution_time_ms=execution_time_ms,
            trace_id=trace_id,
        )
        self.response.agent_insights.append(insight)
        return self
    
    def add_insight_section(self, agent_idx: int, category: str, title: str, content: str,
                           priority: str = "medium", confidence: float = 0.8,
                           supporting_data: Optional[dict] = None) -> "StructuredResponseBuilder":
        """Add an insight section to a specific agent's response."""
        if agent_idx < len(self.response.agent_insights):
            section = InsightSection(
                category=category,
                title=title,
                content=content,
                priority=priority,
                confidence=confidence,
                supporting_data=supporting_data,
            )
            self.response.agent_insights[agent_idx].insights.append(section)
        return self
    
    def set_overall_summary(self, summary: str) -> "StructuredResponseBuilder":
        """Set the overall summary."""
        self.response.overall_summary = summary
        return self
    
    def add_key_decision(self, decision: str) -> "StructuredResponseBuilder":
        """Add a key decision."""
        self.response.key_decisions.append(decision)
        return self
    
    def add_action_item(self, action: str, owner: str, urgency: str = "medium") -> "StructuredResponseBuilder":
        """Add an action item."""
        self.response.action_items.append({
            "action": action,
            "owner": owner,
            "urgency": urgency,
        })
        return self
    
    def set_metrics(self, total_execution_time_ms: float, total_tokens_estimated: int) -> "StructuredResponseBuilder":
        """Set performance metrics."""
        self.response.total_execution_time_ms = total_execution_time_ms
        self.response.total_tokens_estimated = total_tokens_estimated
        return self
    
    def add_error(self, agent_id: str, error_message: str, error_type: str) -> "StructuredResponseBuilder":
        """Add an error entry."""
        self.response.errors.append({
            "agent_id": agent_id,
            "error": error_message,
            "type": error_type,
        })
        self.response.status = ResponseStatus.PARTIAL
        return self
    
    def set_rag_context(self, query: str, results_retrieved: int, sources: List[str],
                       tags_used: List[str], retrieval_time_ms: float) -> "StructuredResponseBuilder":
        """Set RAG context metadata."""
        self.response.rag_context = RAGContext(
            query=query,
            results_retrieved=results_retrieved,
            sources=sources,
            tags_used=tags_used,
            retrieval_time_ms=retrieval_time_ms,
        )
        return self
    
    def set_business_context(self, business_id: int, dataset_count: int = 0) -> "StructuredResponseBuilder":
        """Set business context."""
        self.response.business_context = {
            "business_id": business_id,
            "dataset_count": dataset_count,
        }
        return self
    
    def build(self) -> AgentResponse:
        """Build and return the response."""
        if not self.response.agent_insights:
            self.response.status = ResponseStatus.FAILED
        elif len(self.response.errors) > 0:
            self.response.status = ResponseStatus.PARTIAL
        else:
            self.response.status = ResponseStatus.SUCCESS
        
        return self.response
