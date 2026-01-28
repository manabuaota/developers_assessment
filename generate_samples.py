#!/usr/bin/env python3
"""
Generate sample API responses for the worklog assessment endpoints.
Uses test credentials from the database.
"""
import json
import httpx
from datetime import date, timedelta
import sys

BASE_URL = "http://localhost:8000/api/v1"

def generate_responses():
    """Call endpoints and generate sample responses."""
    responses = {
        "assessment": "WorkLog Settlement System",
        "endpoints": []
    }
    
    # Try to get auth token with test user
    headers = {}
    try:
        print("[*] Attempting to authenticate...")
        login_response = httpx.post(
            f"{BASE_URL}/login/access-token",
            data={
                "username": "test@example.com",
                "password": "password"
            },
            timeout=10
        )
        if login_response.status_code == 200:
            token_data = login_response.json()
            token = token_data.get("access_token")
            headers = {"Authorization": f"Bearer {token}"}
            print(f"[✓] Authenticated as test@example.com")
        else:
            print(f"[!] Login returned {login_response.status_code}")
    except Exception as e:
        print(f"[!] Auth error (continuing without auth): {e}")
    
    today = date.today()
    
    # 1. List all worklogs
    print("[*] Calling GET /worklogs/...")
    try:
        list_response = httpx.get(
            f"{BASE_URL}/worklogs/",
            headers=headers,
            timeout=10
        )
        responses["endpoints"].append({
            "endpoint": "GET /worklogs/",
            "description": "List all worklogs with counts",
            "status_code": list_response.status_code,
            "response_sample": list_response.json()
        })
        print(f"[✓] GET /worklogs/ returned {list_response.status_code}")
    except Exception as e:
        print(f"[!] Error calling /worklogs/: {e}")
    
    # 2. List with filter
    print("[*] Calling GET /worklogs/?remittanceStatus=UNREMITTED...")
    try:
        list_filtered = httpx.get(
            f"{BASE_URL}/worklogs/",
            headers=headers,
            params={"remittanceStatus": "UNREMITTED"},
            timeout=10
        )
        responses["endpoints"].append({
            "endpoint": "GET /worklogs/",
            "query_params": {"remittanceStatus": "UNREMITTED"},
            "description": "List worklogs filtered by UNREMITTED status",
            "status_code": list_filtered.status_code,
            "response_sample": list_filtered.json()
        })
        print(f"[✓] GET /worklogs/?remittanceStatus=UNREMITTED returned {list_filtered.status_code}")
    except Exception as e:
        print(f"[!] Error filtering: {e}")
    
    # 3. Generate remittances
    print("[*] Calling POST /worklogs/generate-remittances...")
    period_start = (today - timedelta(days=30)).isoformat()
    period_end = today.isoformat()
    
    try:
        gen_response = httpx.post(
            f"{BASE_URL}/worklogs/generate-remittances",
            headers=headers,
            params={
                "period_start": period_start,
                "period_end": period_end
            },
            timeout=10
        )
        response_content = gen_response.json() if gen_response.status_code < 400 else {"error": gen_response.text}
        responses["endpoints"].append({
            "endpoint": "POST /worklogs/generate-remittances",
            "query_params": {
                "period_start": period_start,
                "period_end": period_end
            },
            "description": "Generate remittances for all users in the given period (superuser only)",
            "status_code": gen_response.status_code,
            "response_sample": response_content
        })
        print(f"[✓] POST /worklogs/generate-remittances returned {gen_response.status_code}")
    except Exception as e:
        print(f"[!] Error generating remittances: {e}")
    
    return responses

if __name__ == "__main__":
    try:
        print("Generating sample API responses...\n")
        data = generate_responses()
        # Pretty print to console
        print("\n" + "="*60)
        print(json.dumps(data, indent=2, default=str))
        print("="*60)
        # Save to file
        with open("sample-responses.json", "w") as f:
            json.dump(data, f, indent=2, default=str)
        print("\n✓ Sample responses saved to sample-responses.json")
    except Exception as e:
        print(f"Fatal error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
