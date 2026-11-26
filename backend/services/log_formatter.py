"""
Log Formatting Service - Converts agent logs to readable formats
"""

import json
from datetime import datetime
from typing import Any, Optional
from pathlib import Path


class LogFormatter:
    """Formats agent execution logs for human-readable display."""

    @staticmethod
    def format_timestamp(timestamp_str: str) -> str:
        """Convert ISO timestamp to readable format."""
        try:
            dt = datetime.fromisoformat(timestamp_str.replace("Z", "+00:00"))
            return dt.strftime("%Y-%m-%d %H:%M:%S UTC")
        except Exception:
            return timestamp_str

    @staticmethod
    def truncate_text(text: str, max_length: int = 200) -> str:
        """Truncate long text with ellipsis."""
        if len(text) <= max_length:
            return text
        return text[:max_length] + "..."

    @staticmethod
    def format_single_log(log_entry: dict[str, Any], full_detail: bool = False) -> dict[str, Any]:
        """Format a single log entry for display.
        
        Args:
            log_entry: Raw log entry from agent_logs.json
            full_detail: If True, include full result text. If False, truncate.
        
        Returns:
            Formatted log entry with readable fields.
        """
        formatted = {
            "task_id": log_entry.get("task_id", "N/A"),
            "timestamp": LogFormatter.format_timestamp(log_entry.get("timestamp", "N/A")),
            "status": log_entry.get("status", "unknown").upper(),
            "input": log_entry.get("input", "")[:150] + ("..." if len(log_entry.get("input", "")) > 150 else ""),
            "result_preview": LogFormatter.truncate_text(log_entry.get("result", ""), max_length=300),
        }
        
        if full_detail:
            formatted["result_full"] = log_entry.get("result", "")
        
        return formatted

    @staticmethod
    def format_agent_logs(
        agent_logs: dict[str, list[dict[str, Any]]],
        agent_id: Optional[str] = None,
        limit: int = 10,
        full_detail: bool = False
    ) -> dict[str, Any]:
        """Format all or specific agent logs.
        
        Args:
            agent_logs: Dictionary of agent logs from crew.py
            agent_id: Optional specific agent to filter. If None, format all.
            limit: Maximum logs per agent to include
            full_detail: If True, include full result text
        
        Returns:
            Formatted logs organized by agent with metadata.
        """
        formatted_logs = {}
        
        if agent_id:
            # Format specific agent
            logs = agent_logs.get(agent_id, [])[-limit:]
            formatted_logs[agent_id] = [
                LogFormatter.format_single_log(log, full_detail=full_detail)
                for log in logs
            ]
        else:
            # Format all agents
            for aid, logs in agent_logs.items():
                formatted_logs[aid] = [
                    LogFormatter.format_single_log(log, full_detail=full_detail)
                    for log in logs[-limit:]
                ]
        
        return {
            "formatted_logs": formatted_logs,
            "total_agents": len(formatted_logs),
            "metadata": {
                "limit_per_agent": limit,
                "full_detail_included": full_detail,
                "formatted_at": datetime.now().isoformat()
            }
        }

    @staticmethod
    def format_as_table(logs: list[dict[str, Any]]) -> str:
        """Format logs as ASCII table for terminal display.
        
        Args:
            logs: List of formatted log entries
        
        Returns:
            ASCII table string representation
        """
        if not logs:
            return "No logs found."
        
        # Calculate column widths
        task_width = max(len("TASK ID"), max(len(str(log.get("task_id", ""))) for log in logs))
        status_width = max(len("STATUS"), max(len(str(log.get("status", ""))) for log in logs))
        time_width = 25
        input_width = 30

        # Header
        header = (
            f"{'TASK ID':<{task_width}} | "
            f"{'STATUS':<{status_width}} | "
            f"{'TIMESTAMP':<{time_width}} | "
            f"{'INPUT':<{input_width}}"
        )
        separator = "-" * len(header)
        
        lines = [separator, header, separator]
        
        # Rows
        for log in logs:
            lines.append(
                f"{str(log.get('task_id', 'N/A')):<{task_width}} | "
                f"{str(log.get('status', 'N/A')):<{status_width}} | "
                f"{str(log.get('timestamp', 'N/A')):<{time_width}} | "
                f"{LogFormatter.truncate_text(log.get('input', ''), max_length=input_width):<{input_width}}"
            )
        
        lines.append(separator)
        return "\n".join(lines)

    @staticmethod
    def format_summary_stats(agent_logs: dict[str, list[dict[str, Any]]]) -> dict[str, Any]:
        """Generate summary statistics from all logs.
        
        Args:
            agent_logs: Dictionary of agent logs from crew.py
        
        Returns:
            Summary statistics by agent and overall
        """
        stats = {
            "total_executions": 0,
            "total_agents": len(agent_logs),
            "by_agent": {},
            "by_status": {},
            "latest_execution": None
        }
        
        for agent_id, logs in agent_logs.items():
            if not logs:
                continue
            
            status_count = {}
            for log in logs:
                status = log.get("status", "unknown")
                status_count[status] = status_count.get(status, 0) + 1
            
            stats["by_agent"][agent_id] = {
                "total_executions": len(logs),
                "status_breakdown": status_count,
                "latest_execution": LogFormatter.format_timestamp(logs[-1].get("timestamp", "N/A"))
            }
            
            stats["total_executions"] += len(logs)
            
            # Aggregate status counts
            for status, count in status_count.items():
                stats["by_status"][status] = stats["by_status"].get(status, 0) + count
        
        # Find latest execution overall
        all_logs = [log for logs in agent_logs.values() for log in logs]
        if all_logs:
            latest = max(all_logs, key=lambda x: x.get("timestamp", ""))
            stats["latest_execution"] = LogFormatter.format_timestamp(latest.get("timestamp", "N/A"))
        
        return stats
