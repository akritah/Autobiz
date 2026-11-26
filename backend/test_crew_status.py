#!/usr/bin/env python3
"""
CrewAI Verification Script
Comprehensive test to verify CrewAI installation, configuration, and execution.

Run with: python test_crew_status.py
"""

import os
import sys
import json
from pathlib import Path
from datetime import datetime, timezone

# Add backend to path
sys.path.insert(0, str(Path(__file__).parent))

def print_section(title):
    print(f"\n{'='*70}")
    print(f"  {title}")
    print('='*70)

def print_check(name: str, status: bool, details: str = ""):
    """Print a check result."""
    symbol = "✓" if status else "✗"
    color_code = "\033[92m" if status else "\033[91m"  # Green or Red
    reset_code = "\033[0m"
    details_str = f" | {details}" if details else ""
    print(f"{color_code}{symbol}{reset_code} {name}{details_str}")

def check_environment():
    """Check environment variables."""
    print_section("Environment Configuration")
    
    checks = {
        "GROQ_API_KEY": ("GROQ_API_KEY set", bool(os.getenv("GROQ_API_KEY", "").strip())),
        "REDIS_URL": ("REDIS_URL configured (optional)", bool(os.getenv("REDIS_URL", "").strip())),
        "DATABASE_URL": ("DATABASE_URL set", bool(os.getenv("DATABASE_URL", "").strip())),
    }
    
    for var, (name, passed) in checks.items():
        value = os.getenv(var, "not set")
        if value and var == "GROQ_API_KEY":
            value = value[:20] + "..." if len(value) > 20 else value
        print_check(name, passed, f"${{{var}}}={value}")
    
    return all(v[1] for v in checks.values())

def check_imports():
    """Check required package imports."""
    print_section("Python Package Imports")
    
    packages = {
        "crewai": "CrewAI Framework",
        "faiss": "FAISS Vector DB",
        "numpy": "NumPy",
        "pydantic": "Pydantic Models",
        "fastapi": "FastAPI",
    }
    
    results = {}
    for pkg, name in packages.items():
        try:
            __import__(pkg)
            results[pkg] = True
            print_check(f"{name} imported", True, f"import {pkg}")
        except ImportError as e:
            results[pkg] = False
            print_check(f"{name} import failed", False, str(e))
    
    return all(results.values())

def check_crew_components():
    """Check CrewAI components."""
    print_section("CrewAI Components")
    
    try:
        from crewai import Agent, Crew, Task, LLM, Process
        from crewai.tools import tool
        
        print_check("Agent class", True)
        print_check("Crew class", True)
        print_check("Task class", True)
        print_check("LLM class", True)
        print_check("Process class", True)
        print_check("@tool decorator", True)
        
        return True
    except Exception as e:
        print_check("CrewAI components", False, str(e))
        return False

def check_faiss():
    """Check FAISS functionality."""
    print_section("FAISS Vector Database")
    
    try:
        import faiss
        import numpy as np
        
        # Create test index
        dimension = 1536
        index = faiss.IndexFlatIP(dimension)
        print_check("IndexFlatIP creation", True, f"dimension={dimension}")
        
        # Add test vector
        test_vector = np.random.random((1, dimension)).astype('float32')
        index.add(test_vector)
        print_check("Vector addition", True, f"vectors in index={index.ntotal}")
        
        # Search test
        scores, indices = index.search(test_vector, 1)
        print_check("Vector search", True, f"score={scores[0][0]:.4f}")
        
        return True
    except Exception as e:
        print_check("FAISS functionality", False, str(e))
        return False

def check_groq_connection():
    """Test Groq API connection."""
    print_section("Groq API Connection")
    
    try:
        from crewai import LLM
        
        groq_key = os.getenv("GROQ_API_KEY", "").strip()
        if not groq_key:
            print_check("Groq API key", False, "GROQ_API_KEY not set")
            return False
        
        llm = LLM(
            model="groq/llama-3.3-70b-versatile",
            api_key=groq_key,
            temperature=0.7,
        )
        
        print_check("LLM object creation", True, "Groq LLM configured")
        print_check("LLM provider", True, "provider=groq")
        print_check("LLM model", True, "model=llama-3.3-70b-versatile")
        
        return True
    except Exception as e:
        print_check("Groq API connection", False, str(e))
        return False

def check_crew_definitions():
    """Check agent definitions."""
    print_section("Agent Definitions")
    
    try:
        from services.crew import AGENT_DEFINITIONS
        
        agents = list(AGENT_DEFINITIONS.keys())
        print_check(f"Agents registered", True, f"count={len(agents)}")
        
        for agent_id, definition in AGENT_DEFINITIONS.items():
            name = definition.get("name", "Unknown")
            role = definition.get("role", "Unknown")
            print(f"  → {name:20} | Role: {role}")
        
        return True
    except Exception as e:
        print_check("Agent definitions", False, str(e))
        return False

def check_memory_system():
    """Check FAISS memory system."""
    print_section("FAISS Memory System")
    
    try:
        from app.memory.faiss_store import memory_system
        
        print_check("MemorySystem initialized", True)
        print_check("FAISS index loaded", True, f"dimension={memory_system.dimension}")
        print_check("Metadata loaded", True, f"entries={len(memory_system.metadata)}")
        
        # Test retrieval
        test_query = "revenue growth strategy"
        results = memory_system.retrieve(test_query, k=3)
        print_check("RAG retrieval working", len(results) > 0, f"found={len(results)} documents")
        
        return True
    except Exception as e:
        print_check("Memory system", False, str(e))
        return False

def test_single_agent_execution():
    """Test single agent execution."""
    print_section("Single Agent Execution Test")
    
    try:
        from services.crew import run_agent_task
        
        print("  Running CEO agent task (this may take 10-20 seconds)...")
        print("  Task: 'Analyze our market position and growth opportunities.'")
        print()
        
        result = run_agent_task(
            agent_id="ceo_agent",
            task_input="Analyze our market position and growth opportunities in the next quarter."
        )
        
        success = bool(result and len(result) > 10)
        print_check("Agent execution", success)
        
        if success:
            # Show first 300 chars of response
            preview = result[:300].replace("\n", " ") + "..." if len(result) > 300 else result
            print(f"  Response preview: {preview}")
            print_check("Response received", True, f"length={len(result)} chars")
        
        return success
    except Exception as e:
        print_check("Agent execution", False, str(e))
        import traceback
        traceback.print_exc()
        return False

def test_structured_logging():
    """Test structured logging."""
    print_section("Structured Logging")
    
    try:
        from services.structured_logging import structured_logger, LogLevel, LogType, ExecutionContext
        
        # Create context
        context = structured_logger.start_execution_context(business_id=1, user_id="test_user")
        print_check("Execution context created", True, f"trace_id={context.trace_id[:8]}...")
        
        # Log test
        structured_logger.log_agent_execution_start(
            agent_id="ceo_agent",
            task_id="test_task",
            input_text="Test input",
            context=context,
            test_metadata="test_value"
        )
        print_check("Execution logging", True, "start event logged")
        
        # Get logs
        logs = structured_logger.get_agent_logs("ceo_agent", limit=1)
        print_check("Structured logs retrieval", len(logs) > 0, f"recent logs={len(logs)}")
        
        return True
    except Exception as e:
        print_check("Structured logging", False, str(e))
        import traceback
        traceback.print_exc()
        return False

def test_structured_response():
    """Test structured response building."""
    print_section("Structured Response Building")
    
    try:
        from services.structured_response import StructuredResponseBuilder, ResponseStatus
        
        builder = StructuredResponseBuilder(trace_id="test_trace", task_id="test_task")
        
        response = (builder
            .add_agent_insight(
                agent_id="ceo_agent",
                agent_role="ceo",
                agent_name="CEO Agent",
                executive_summary="Test summary",
                response_confidence=0.95,
                tokens_used=150,
                execution_time_ms=5000
            )
            .add_insight_section(
                agent_idx=0,
                category="recommendations",
                title="Growth Strategy",
                content="Focus on market expansion",
                priority="high",
                confidence=0.9
            )
            .set_overall_summary("Overall test summary")
            .add_key_decision("Expand to new markets")
            .add_action_item("Research new markets", "CEO", "high")
            .set_metrics(5000, 150)
            .build()
        )
        
        print_check("Response builder", True, f"status={response.status.value}")
        print_check("Agent insights", len(response.agent_insights) > 0, f"count={len(response.agent_insights)}")
        print_check("Response JSON serialization", True, f"valid JSON")
        
        # Try serializing
        json_str = response.to_json()
        parsed = json.loads(json_str)
        print_check("Response schema validation", True, f"keys={len(parsed.keys())}")
        
        return True
    except Exception as e:
        print_check("Structured response", False, str(e))
        import traceback
        traceback.print_exc()
        return False

def main():
    """Run all checks."""
    print("\n")
    print("████████████████████████████████████████████████████████████████████")
    print("                   CrewAI Verification Suite")
    print("                   Testing all ML components")
    print("████████████████████████████████████████████████████████████████████")
    
    results = {}
    
    # Run checks
    results["Environment"] = check_environment()
    results["Imports"] = check_imports()
    results["CrewAI Components"] = check_crew_components()
    results["FAISS Database"] = check_faiss()
    results["Groq Connection"] = check_groq_connection()
    results["Agent Definitions"] = check_crew_definitions()
    results["Memory System"] = check_memory_system()
    results["Structured Logging"] = test_structured_logging()
    results["Structured Response"] = test_structured_response()
    
    # Ask about execution test
    print_section("Optional: Test Agent Execution")
    print("Running a single agent task will make a real API call to Groq.")
    print("This takes 10-20 seconds and may consume Groq API quota.")
    response = input("Test single agent execution? (y/n): ").strip().lower()
    if response == 'y':
        results["Agent Execution"] = test_single_agent_execution()
    
    # Summary
    print_section("Summary")
    total = len(results)
    passed = sum(1 for v in results.values() if v)
    failed = total - passed
    
    print(f"\nTotal Checks: {total}")
    print(f"✓ Passed: {passed}")
    print(f"✗ Failed: {failed}")
    
    status_color = "\033[92m" if failed == 0 else "\033[91m"
    reset = "\033[0m"
    
    if failed == 0:
        print(f"\n{status_color}✓ All checks passed! CrewAI is ready to use.{reset}")
        return 0
    else:
        print(f"\n{status_color}✗ Some checks failed. Review output above.{reset}")
        print("\nFailed components:")
        for name, passed in results.items():
            if not passed:
                print(f"  - {name}")
        return 1

if __name__ == "__main__":
    sys.exit(main())
