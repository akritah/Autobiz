"""
Structured Logging Module for AI Agent Operations

Provides consistent, schema-validated logging for agent execution, RAG retrieval,
and system operations with performance metrics and trace IDs.
"""

import json
import time
from datetime import datetime, timezone
from enum import Enum
from pathlib import Path
from typing import Any, Optional
from dataclasses import dataclass, asdict, field
from uuid import uuid4

class LogLevel(str, Enum):
    """Log severity levels."""
    DEBUG = "DEBUG"
    INFO = "INFO"
    WARNING = "WARNING"
    ERROR = "ERROR"
    CRITICAL = "CRITICAL"

class LogType(str, Enum):
    """Categories of logs."""
    AGENT_EXECUTION = "agent_execution"
    AGENT_RESPONSE = "agent_response"
    RAG_RETRIEVAL = "rag_retrieval"
    TOOL_CALL = "tool_call"
    ERROR = "error"
    PERFORMANCE = "performance"
    SYSTEM = "system"

@dataclass
class PerformanceMetrics:
    """Metrics about operation performance."""
    execution_time_ms: float
    tokens_estimated: int = 0
    memory_impact_mb: float = 0.0
    cache_hit: bool = False
    vectordb_queries: int = 0

@dataclass
class ExecutionContext:
    """Context for tracking execution through system."""
    trace_id: str = field(default_factory=lambda: str(uuid4()))
    session_id: Optional[str] = None
    business_id: Optional[int] = None
    user_id: Optional[str] = None
    parent_trace_id: Optional[str] = None

@dataclass
class StructuredLog:
    """Schema for all structured logs."""
    timestamp: str
    trace_id: str
    log_level: LogLevel
    log_type: LogType
    
    # Core data
    agent_id: Optional[str] = None
    task_id: Optional[str] = None
    action: Optional[str] = None
    status: str = "pending"  # pending, executing, completed, failed
    
    # Input/Output
    input_text: Optional[str] = None
    output_text: Optional[str] = None
    
    # Metadata
    metadata: dict[str, Any] = field(default_factory=dict)
    
    # Performance
    metrics: Optional[PerformanceMetrics] = None
    
    # Error handling
    error_message: Optional[str] = None
    error_type: Optional[str] = None
    stack_trace: Optional[str] = None
    
    # Extra context
    context: Optional[ExecutionContext] = None

    def to_dict(self) -> dict[str, Any]:
        """Convert to dictionary, handling complex types."""
        result = asdict(self)
        
        # Convert enums to strings
        if isinstance(result.get("log_level"), LogLevel):
            result["log_level"] = result["log_level"].value
        if isinstance(result.get("log_type"), LogType):
            result["log_type"] = result["log_type"].value
        result["status"] = self.status
        
        # Convert nested dataclasses
        if self.metrics:
            result["metrics"] = asdict(self.metrics)
        if self.context:
            result["context"] = asdict(self.context)
        
        return result

class StructuredLogger:
    """Centralized structured logging for all agent operations."""
    
    def __init__(self, log_file: Optional[Path] = None):
        self.log_file = log_file or (Path(__file__).parent.parent / "data" / "structured_logs.jsonl")
        self.log_file.parent.mkdir(exist_ok=True)
        self.execution_contexts: dict[str, ExecutionContext] = {}
    
    def start_execution_context(self, business_id: Optional[int] = None, 
                               user_id: Optional[str] = None,
                               session_id: Optional[str] = None) -> ExecutionContext:
        """Create a new execution context and return trace ID."""
        context = ExecutionContext(
            business_id=business_id,
            user_id=user_id,
            session_id=session_id
        )
        self.execution_contexts[context.trace_id] = context
        return context
    
    def _write_log(self, log: StructuredLog) -> None:
        """Write log to file in JSONL format."""
        try:
            with open(self.log_file, "a", encoding="utf-8") as f:
                f.write(json.dumps(log.to_dict(), ensure_ascii=False) + "\n")
        except Exception as e:
            print(f"[StructuredLogger] Failed to write log: {e}")
    
    def log_agent_execution_start(self, agent_id: str, task_id: str, 
                                  input_text: str, context: Optional[ExecutionContext] = None,
                                  **metadata) -> tuple[str, StructuredLog]:
        """Log the start of agent execution."""
        if context is None:
            context = self.start_execution_context()
        
        log = StructuredLog(
            timestamp=datetime.now(timezone.utc).isoformat(),
            trace_id=context.trace_id,
            log_level=LogLevel.INFO,
            log_type=LogType.AGENT_EXECUTION,
            agent_id=agent_id,
            task_id=task_id,
            action="start",
            status="executing",
            input_text=input_text,
            metadata=metadata,
            context=context
        )
        self._write_log(log)
        return context.trace_id, log
    
    def log_agent_response(self, trace_id: str, agent_id: str, task_id: str,
                          output_text: str, execution_time_ms: float,
                          tokens_estimated: int = 0,
                          **metadata) -> StructuredLog:
        """Log successful agent response with performance metrics."""
        context = self.execution_contexts.get(trace_id)
        
        log = StructuredLog(
            timestamp=datetime.now(timezone.utc).isoformat(),
            trace_id=trace_id,
            log_level=LogLevel.INFO,
            log_type=LogType.AGENT_RESPONSE,
            agent_id=agent_id,
            task_id=task_id,
            action="complete",
            status="completed",
            output_text=output_text,
            metrics=PerformanceMetrics(
                execution_time_ms=execution_time_ms,
                tokens_estimated=tokens_estimated
            ),
            metadata=metadata,
            context=context
        )
        self._write_log(log)
        return log
    
    def log_rag_retrieval(self, trace_id: str, query: str, results_count: int,
                         execution_time_ms: float, tags_used: list[str] = None,
                         **metadata) -> StructuredLog:
        """Log RAG vector database retrieval."""
        context = self.execution_contexts.get(trace_id)
        
        log = StructuredLog(
            timestamp=datetime.now(timezone.utc).isoformat(),
            trace_id=trace_id,
            log_level=LogLevel.DEBUG,
            log_type=LogType.RAG_RETRIEVAL,
            action="retrieve",
            status="completed",
            input_text=query,
            metrics=PerformanceMetrics(
                execution_time_ms=execution_time_ms,
                vectordb_queries=1
            ),
            metadata={
                "results_count": results_count,
                "tags_used": tags_used or [],
                **metadata
            },
            context=context
        )
        self._write_log(log)
        return log
    
    def log_tool_call(self, trace_id: str, tool_name: str, agent_id: str,
                     input_params: dict[str, Any], output: str,
                     execution_time_ms: float, **metadata) -> StructuredLog:
        """Log CrewAI tool call execution."""
        context = self.execution_contexts.get(trace_id)
        
        log = StructuredLog(
            timestamp=datetime.now(timezone.utc).isoformat(),
            trace_id=trace_id,
            log_level=LogLevel.DEBUG,
            log_type=LogType.TOOL_CALL,
            agent_id=agent_id,
            action=f"tool_{tool_name}",
            status="completed",
            input_text=json.dumps(input_params),
            output_text=output,
            metrics=PerformanceMetrics(execution_time_ms=execution_time_ms),
            metadata={"tool_name": tool_name, **metadata},
            context=context
        )
        self._write_log(log)
        return log
    
    def log_error(self, trace_id: str, agent_id: str, task_id: str,
                 error_message: str, error_type: str, stack_trace: str = "",
                 input_text: str = "", **metadata) -> StructuredLog:
        """Log error during agent execution."""
        context = self.execution_contexts.get(trace_id)
        
        log = StructuredLog(
            timestamp=datetime.now(timezone.utc).isoformat(),
            trace_id=trace_id,
            log_level=LogLevel.ERROR,
            log_type=LogType.ERROR,
            agent_id=agent_id,
            task_id=task_id,
            action="error",
            status="failed",
            input_text=input_text,
            error_message=error_message,
            error_type=error_type,
            stack_trace=stack_trace,
            metadata=metadata,
            context=context
        )
        self._write_log(log)
        return log
    
    def get_trace_logs(self, trace_id: str) -> list[dict[str, Any]]:
        """Retrieve all logs for a specific trace ID."""
        logs = []
        try:
            if self.log_file.exists():
                with open(self.log_file, "r", encoding="utf-8") as f:
                    for line in f:
                        if line.strip():
                            log_dict = json.loads(line)
                            if log_dict.get("trace_id") == trace_id:
                                logs.append(log_dict)
        except Exception as e:
            print(f"[StructuredLogger] Failed to read logs: {e}")
        
        return logs
    
    def get_agent_logs(self, agent_id: str, limit: int = 50) -> list[dict[str, Any]]:
        """Retrieve recent logs for a specific agent."""
        logs = []
        try:
            if self.log_file.exists():
                with open(self.log_file, "r", encoding="utf-8") as f:
                    for line in f:
                        if line.strip():
                            log_dict = json.loads(line)
                            if log_dict.get("agent_id") == agent_id:
                                logs.append(log_dict)
        except Exception as e:
            print(f"[StructuredLogger] Failed to read logs: {e}")
        
        return logs[-limit:]


# Global logger instance
structured_logger = StructuredLogger()
