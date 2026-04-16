#!/usr/bin/env python3
"""
Test script to validate all 5 agents work independently.

Run from backend directory:
  python test_agents.py

Expected output:
  [PASS] ceo_agent
  [PASS] marketing_agent
  [PASS] sales_agent
  [PASS] finance_agent
  [PASS] operations_agent

  Summary: 5/5 agents passed
"""

import os
import sys
from datetime import datetime
import requests

# Ensure backend is in path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from services.crew import run_agent_task, AGENT_DEFINITIONS

BASE_URL = "http://localhost:8000"
DEMO_EMAIL = "demo@example.com"
DEMO_PASSWORD = "demo123"

AGENT_IDS = [
    "ceo_agent",
    "marketing_agent",
    "sales_agent",
    "finance_agent",
    "operations_agent",
]

# Simple test prompt that works for all agents
TEST_PROMPT = "What are your top 3 priorities for improving business performance in the next quarter?"


def test_agent(agent_id: str) -> bool:
    """
    Test a single agent by running a task.
    
    Returns:
        True if agent succeeded, False otherwise
    """
    definition = AGENT_DEFINITIONS.get(agent_id)
    if not definition:
        print(f"[FAIL] {agent_id} - NOT FOUND")
        return False
    
    try:
        print(f"\n  Testing {agent_id} ({definition['role']})...", end=" ", flush=True)
        result = run_agent_task(agent_id, TEST_PROMPT)
        
        if result and len(result) > 10:  # Basic sanity check
            print(f"[PASS]")
            print(f"    Result length: {len(result)} chars")
            return True
        else:
            print(f"[FAIL] - Empty or invalid response")
            return False
            
    except Exception as e:
        err_msg = str(e)[:80]
        print(f"[FAIL] - {err_msg}")
        return False


def test_full_crew_endpoint() -> bool:
    """Step 6: Validate full crew endpoint over HTTP with bearer token."""
    print("\n  Testing full crew endpoint (/api/agents/crew/run)...", end=" ", flush=True)

    try:
        login_response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json={"email": DEMO_EMAIL, "password": DEMO_PASSWORD},
            timeout=15,
        )
        if login_response.status_code != 200:
            print(f"[FAIL] - login failed ({login_response.status_code})")
            return False

        token = login_response.json().get("access_token")
        if not token:
            print("[FAIL] - access_token missing")
            return False

        response = requests.post(
            f"{BASE_URL}/api/agents/crew/run",
            json={"input": "Give a brief one-sentence status from each department.", "context": {}},
            headers={"Authorization": f"Bearer {token}"},
            timeout=120,
        )

        if response.status_code != 200:
            print(f"[FAIL] - expected 200, got {response.status_code}")
            return False

        data = response.json()
        required_fields = ["task_id", "result", "agents_used"]
        missing = [field for field in required_fields if field not in data]
        if missing:
            print(f"[FAIL] - missing fields: {', '.join(missing)}")
            return False

        agents_used = data.get("agents_used", [])
        if not isinstance(agents_used, list) or len(agents_used) != 5:
            print("[FAIL] - agents_used length is not 5")
            return False

        result_text = str(data.get("result") or "")
        print("[PASS]")
        print(f"    Full crew result (first 400 chars): {result_text[:400]}")
        return True

    except Exception as e:
        print(f"[FAIL] - {str(e)[:120]}")
        return False


def main():
    print("\n" + "=" * 70)
    print("AGENT VALIDATION TEST")
    print("=" * 70)
    print(f"Testing at: {datetime.now().isoformat()}")
    print(f"Groq API Key: {'SET' if os.getenv('GROQ_API_KEY') else 'NOT SET'}")
    print(f"Redis URL: {'SET' if os.getenv('REDIS_URL') else 'EMPTY (expected)'}")
    
    results = {}
    for agent_id in AGENT_IDS:
        results[agent_id] = test_agent(agent_id)

    results["full_crew"] = test_full_crew_endpoint()
    
    # Summary
    passed = sum(1 for v in results.values() if v)
    total = len(results)
    
    print("\n" + "=" * 70)
    print("SUMMARY")
    print("=" * 70)
    for agent_id, success in results.items():
        status = "[PASS]" if success else "[FAIL]"
        print(f"  {status}: {agent_id}")
    
    print(f"\nResult: {passed}/{total} tests passed (5 individual + 1 full crew)")
    print("=" * 70 + "\n")
    
    return passed == total


if __name__ == "__main__":
    success = main()
    sys.exit(0 if success else 1)

