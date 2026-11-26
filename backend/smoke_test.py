#!/usr/bin/env python3
"""
Smoke Test Suite for AI Business Automation Platform
Tests all critical endpoints across frontend+backend integration.
Run with: python smoke_test.py
"""

import requests
import sys
import io
from datetime import datetime

if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")
    sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding="utf-8", errors="replace")

BASE_URL = "http://localhost:8000"
DEMO_EMAIL = "smoke@example.com"
DEMO_PASSWORD = "demo123"

# Test results tracking
results = []
access_token = None


def print_step(step_num, name):
    """Print test step header."""
    print(f"\n{'='*60}")
    print(f"Step {step_num}: {name}")
    print('='*60)


def test_pass(step_num, msg=""):
    """Log a passing test."""
    result_msg = f"✓ PASS - Step {step_num}"
    if msg:
        result_msg += f": {msg}"
    print(f"  {result_msg}")
    results.append((step_num, "PASS", msg))


def test_fail(step_num, msg=""):
    """Log a failing test."""
    result_msg = f"✗ FAIL - Step {step_num}"
    if msg:
        result_msg += f": {msg}"
    print(f"  {result_msg}")
    results.append((step_num, "FAIL", msg))


def get_headers():
    """Get auth headers with token."""
    if access_token:
        return {"Authorization": f"Bearer {access_token}"}
    return {}


# ============================================================================
# STEP 1: Health Check
# ============================================================================
def test_health_check():
    print_step(1, "Health check")
    try:
        response = requests.get(f"{BASE_URL}/health", timeout=5)
        print(f"  Status: {response.status_code}")
        print(f"  Response: {response.json()}")
        
        if response.status_code != 200:
            test_fail(1, f"Expected 200, got {response.status_code}")
            return False
        
        data = response.json()
        if "status" not in data or data.get("status") != "ok":
            test_fail(1, "Health status is not 'ok'")
            return False
        
        test_pass(1, "Health check successful")
        return True
    except Exception as e:
        test_fail(1, str(e))
        return False


# ============================================================================
# STEP 2: Login
# ============================================================================
def test_login():
    global access_token
    print_step(2, "Login")
    try:
        payload = {"email": DEMO_EMAIL, "password": DEMO_PASSWORD}
        register_response = requests.post(
            f"{BASE_URL}/api/auth/register",
            json={**payload, "full_name": "Smoke Test User"},
            timeout=5,
        )
        if register_response.status_code not in (200, 400):
            test_fail(2, f"Registration setup failed: {register_response.status_code}")
            return False
        response = requests.post(
            f"{BASE_URL}/api/auth/login",
            json=payload,
            timeout=5
        )
        print(f"  Status: {response.status_code}")
        print(f"  Response: {response.json()}")
        
        if response.status_code != 200:
            test_fail(2, f"Expected 200, got {response.status_code}")
            return False
        
        data = response.json()
        required_fields = ["access_token", "token_type", "user"]
        for field in required_fields:
            if field not in data:
                test_fail(2, f"Missing field: {field}")
                return False
        
        user = data.get("user", {})
        user_fields = ["id", "email", "name", "role"]
        for field in user_fields:
            if field not in user:
                test_fail(2, f"Missing user field: {field}")
                return False
        
        access_token = data["access_token"]
        test_pass(2, f"Logged in as {user.get('email')}, token acquired")
        return True
    except Exception as e:
        test_fail(2, str(e))
        return False


# ============================================================================
# STEP 3: Dashboard Metrics
# ============================================================================
def test_dashboard_metrics():
    print_step(3, "Dashboard metrics")
    try:
        response = requests.get(
            f"{BASE_URL}/api/dashboard/metrics",
            headers=get_headers(),
            timeout=5
        )
        print(f"  Status: {response.status_code}")
        data = response.json()
        print(f"  Keys: {list(data.keys())}")
        
        if response.status_code != 200:
            test_fail(3, f"Expected 200, got {response.status_code}")
            return False
        
        required_keys = ["total_revenue", "inventory_health_score", "pricing_accuracy", "active_alerts"]
        for key in required_keys:
            if key not in data:
                test_fail(3, f"Missing key: {key}")
                return False
        
        test_pass(3, "Metrics retrieved successfully")
        return True
    except Exception as e:
        test_fail(3, str(e))
        return False


# ============================================================================
# STEP 4: Dashboard Summary
# ============================================================================
def test_dashboard_summary():
    print_step(4, "Dashboard summary")
    try:
        response = requests.get(
            f"{BASE_URL}/api/dashboard/summary",
            headers=get_headers(),
            timeout=5
        )
        print(f"  Status: {response.status_code}")
        
        if response.status_code != 200:
            test_fail(4, f"Expected 200, got {response.status_code}")
            return False
        
        data = response.json()
        if not isinstance(data, dict):
            test_fail(4, "Response is not a dict")
            return False
        
        test_pass(4, "Summary retrieved successfully")
        return True
    except Exception as e:
        test_fail(4, str(e))
        return False


# ============================================================================
# STEP 5: Agents List
# ============================================================================
def test_agents_list():
    print_step(5, "Agents list")
    try:
        response = requests.get(
            f"{BASE_URL}/api/agents",
            headers=get_headers(),
            timeout=5
        )
        print(f"  Status: {response.status_code}")
        data = response.json()
        print(f"  Response type: {type(data).__name__}")
        
        if response.status_code != 200 or not isinstance(data, list):
            test_fail(5, f"Expected 200, got {response.status_code}")
            return False
        
        agents = data
        if not isinstance(agents, list) or len(agents) == 0:
            test_fail(5, "Agents is not a non-empty list")
            return False
        
        # Check first agent structure
        agent = agents[0]
        required_fields = ["id", "name", "status", "description"]
        for field in required_fields:
            if field not in agent:
                test_fail(5, f"Agent missing field: {field}")
                return False
        
        test_pass(5, f"Retrieved {len(agents)} agents")
        return True
    except Exception as e:
        test_fail(5, str(e))
        return False


# ============================================================================
# STEP 6: Agent Status
# ============================================================================
def test_agent_status():
    print_step(6, "Agent status (ceo_agent)")
    try:
        response = requests.get(
            f"{BASE_URL}/api/agents/ceo_agent/status",
            headers=get_headers(),
            timeout=5
        )
        print(f"  Status: {response.status_code}")
        print(f"  Response: {response.json()}")
        
        if response.status_code != 200:
            test_fail(6, f"Expected 200, got {response.status_code}")
            return False
        
        data = response.json()
        if "id" not in data or "status" not in data:
            test_fail(6, "Missing id or status fields")
            return False
        
        test_pass(6, f"Agent status: {data.get('status')}")
        return True
    except Exception as e:
        test_fail(6, str(e))
        return False


# ============================================================================
# STEP 7: Agent Execute
# ============================================================================
def test_agent_execute():
    print_step(7, "Agent execute")
    try:
        payload = {"input": "Check stock levels for all products", "context": {}}
        response = requests.post(
            f"{BASE_URL}/api/agents/ceo_agent/execute",
            json=payload,
            headers=get_headers(),
            timeout=5
        )
        print(f"  Status: {response.status_code}")
        print(f"  Response: {response.json()}")
        
        if response.status_code != 200:
            test_fail(7, f"Expected 200, got {response.status_code}")
            return False
        
        data = response.json()
        required_fields = ["task_id", "status"]
        for field in required_fields:
            if field not in data:
                test_fail(7, f"Missing field: {field}")
                return False
        
        test_pass(7, f"Task queued: {data.get('task_id')}")
        return True
    except Exception as e:
        test_fail(7, str(e))
        return False


# ============================================================================
# STEP 8: Chat
# ============================================================================
def test_chat():
    print_step(8, "Chat")
    try:
        payload = {"message": "Which products need restocking?", "conversation_id": None}
        response = requests.post(
            f"{BASE_URL}/api/chat",
            json=payload,
            headers=get_headers(),
            timeout=5
        )
        print(f"  Status: {response.status_code}")
        data = response.json()
        print(f"  Response type: {type(data).__name__}")
        
        if response.status_code != 200:
            test_fail(8, f"Expected 200, got {response.status_code}")
            return False
        
        required_fields = ["reply", "conversation_id", "timestamp"]
        for field in required_fields:
            if field not in data:
                test_fail(8, f"Missing field: {field}")
                return False
        
        test_pass(8, f"Chat received reply, conversation: {data.get('conversation_id')}")
        return True
    except Exception as e:
        test_fail(8, str(e))
        return False


# ============================================================================
# STEP 9: Chat Conversations List
# ============================================================================
def test_chat_conversations():
    print_step(9, "Chat conversations list")
    try:
        response = requests.get(
            f"{BASE_URL}/api/chat/conversations",
            headers=get_headers(),
            timeout=5
        )
        print(f"  Status: {response.status_code}")
        data = response.json()
        print(f"  Response type: {type(data).__name__}")
        
        if response.status_code != 200 or not isinstance(data, list):
            test_fail(9, f"Expected 200, got {response.status_code}")
            return False
        
        conversations = data
        if not isinstance(conversations, list):
            test_fail(9, "Conversations is not a list")
            return False
        
        test_pass(9, f"Retrieved {len(conversations)} conversations")
        return True
    except Exception as e:
        test_fail(9, str(e))
        return False


# ============================================================================
# STEP 10: Reports List
# ============================================================================
def test_reports_list():
    print_step(10, "Reports list")
    try:
        response = requests.get(
            f"{BASE_URL}/api/reports",
            headers=get_headers(),
            timeout=5
        )
        print(f"  Status: {response.status_code}")
        data = response.json()
        print(f"  Response keys: {list(data.keys())}")
        
        if response.status_code != 200:
            test_fail(10, f"Expected 200, got {response.status_code}")
            return False
        
        reports = data.get("reports", [])
        if not isinstance(reports, list):
            test_fail(10, "Reports is not a list")
            return False
        
        test_pass(10, f"Retrieved {len(reports)} reports")
        return True
    except Exception as e:
        test_fail(10, str(e))
        return False


# ============================================================================
# STEP 11: Reports Generate
# ============================================================================
def test_reports_generate():
    print_step(11, "Reports generate")
    try:
        payload = {
            "report_type": "inventory",
            "date_range": {"start": "2024-01-01", "end": "2024-12-31"}
        }
        response = requests.post(
            f"{BASE_URL}/api/reports/generate",
            json=payload,
            headers=get_headers(),
            timeout=5
        )
        print(f"  Status: {response.status_code}")
        print(f"  Response: {response.json()}")
        
        if response.status_code != 200:
            test_fail(11, f"Expected 200, got {response.status_code}")
            return False
        
        data = response.json()
        required_fields = ["report_id", "status"]
        for field in required_fields:
            if field not in data:
                test_fail(11, f"Missing field: {field}")
                return False
        
        test_pass(11, f"Report generation queued: {data.get('report_id')}")
        return True
    except Exception as e:
        test_fail(11, str(e))
        return False


# ============================================================================
# STEP 12: Integration Status (Shopify)
# ============================================================================
def test_integration_shopify():
    print_step(12, "Integration status (shopify)")
    try:
        response = requests.get(
            f"{BASE_URL}/api/integrations/shopify/status",
            headers=get_headers(),
            timeout=5
        )
        print(f"  Status: {response.status_code}")
        print(f"  Response: {response.json()}")
        
        if response.status_code != 200:
            test_fail(12, f"Expected 200, got {response.status_code}")
            return False
        
        data = response.json()
        required_fields = ["service", "connected", "last_sync", "health"]
        for field in required_fields:
            if field not in data:
                test_fail(12, f"Missing field: {field}")
                return False
        
        test_pass(12, f"Shopify integration status: {data.get('connected')}")
        return True
    except Exception as e:
        test_fail(12, str(e))
        return False


# ============================================================================
# STEP 13: Integration Status (Stripe)
# ============================================================================
def test_integration_stripe():
    print_step(13, "Integration status (stripe)")
    try:
        response = requests.get(
            f"{BASE_URL}/api/integrations/stripe/status",
            headers=get_headers(),
            timeout=5
        )
        print(f"  Status: {response.status_code}")
        
        if response.status_code != 200:
            test_fail(13, f"Expected 200, got {response.status_code}")
            return False
        
        test_pass(13, "Stripe integration status retrieved")
        return True
    except Exception as e:
        test_fail(13, str(e))
        return False


# ============================================================================
# STEP 14: Integration Status (Google Analytics)
# ============================================================================
def test_integration_google_analytics():
    print_step(14, "Integration status (google_analytics)")
    try:
        response = requests.get(
            f"{BASE_URL}/api/integrations/google_analytics/status",
            headers=get_headers(),
            timeout=5
        )
        print(f"  Status: {response.status_code}")
        
        if response.status_code != 200:
            test_fail(14, f"Expected 200, got {response.status_code}")
            return False
        
        test_pass(14, "Google Analytics integration status retrieved")
        return True
    except Exception as e:
        test_fail(14, str(e))
        return False


# ============================================================================
# MAIN TEST RUNNER
# ============================================================================
def main():
    print("\n" + "="*60)
    print("SMOKE TEST SUITE - AI Business Automation Platform")
    print("="*60)
    print(f"Target Backend: {BASE_URL}")
    print(f"Start Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")

    # Run all tests in order
    test_functions = [
        test_health_check,
        test_login,
        test_dashboard_metrics,
        test_dashboard_summary,
        test_agents_list,
        test_agent_status,
        test_agent_execute,
        test_chat,
        test_chat_conversations,
        test_reports_list,
        test_reports_generate,
        test_integration_shopify,
        test_integration_stripe,
        test_integration_google_analytics,
    ]

    for func in test_functions:
        try:
            func()
        except Exception as e:
            print(f"ERROR in {func.__name__}: {e}")

    # Print summary
    print("\n" + "="*60)
    print("SMOKE TEST RESULTS SUMMARY")
    print("="*60)
    
    passed = sum(1 for _, status, _ in results if status == "PASS")
    failed = sum(1 for _, status, _ in results if status == "FAIL")
    total = len(results)
    
    print(f"\nTotal: {total} tests")
    print(f"Passed: {passed}")
    print(f"Failed: {failed}")
    
    if failed > 0:
        print(f"\n❌ FAILED TESTS:")
        for step, status, msg in results:
            if status == "FAIL":
                print(f"  Step {step}: {msg}")
    
    print("\n" + "="*60)
    if failed == 0:
        print("✓ ALL TESTS PASSED!")
    else:
        print(f"✗ {failed} TEST(S) FAILED")
    print("="*60 + "\n")
    
    return 0 if failed == 0 else 1


if __name__ == "__main__":
    sys.exit(main())
