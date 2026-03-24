import requests
import uuid
import datetime
import json
import os
import sys

# Add current directory to path so we can import sql_queries
sys.path.append(os.getcwd())
from sql_queries import supabase

def test_plan_enforcement():
    # 1. Create a dummy company for testing
    company_id = str(uuid.uuid4())
    api_key = f"sk_test_enforce_{uuid.uuid4().hex[:10]}"
    
    # We use a real company name just to be safe with any potential validation
    test_company = {
        "id": company_id,
        "name": "Test Enforcement Corp",
        "api_key": api_key,
        "plan": "starter",
        "plan_status": "suspended"
    }
    
    try:
        supabase.table("companies").insert(test_company).execute()
        print(f"Created test company {company_id} with status=suspended")

        # 2. Test Suspended Status
        url = "http://localhost:5000/api/v1/auth/verify"
        payload = {"api_key": api_key, "identifier": "demo", "url": "test.com"}
        
        print("Testing suspended status...")
        res = requests.post(url, json=payload)
        print(f"Suspended Test Response: {res.status_code}")
        if res.status_code == 403:
            reason = res.json().get("reason", "")
            print(f"Reason: {reason}")
            if "suspended" in reason.lower():
                print("✅ Correctly blocked suspended account")
            else:
                print("❌ Blocked but reason was not 'suspended'")
        else:
            print(f"❌ Expected 403 but got {res.status_code}")

        # 3. Test Expired Trial
        # Trial date in the past
        yesterday = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=1)).isoformat()
        supabase.table("companies").update({"plan_status": "trial", "trial_ends_at": yesterday}).eq("id", company_id).execute()
        print(f"\nUpdated company to status=trial, expired at {yesterday}")
        
        print("Testing expired trial...")
        res = requests.post(url, json=payload)
        print(f"Expired Trial Response: {res.status_code}")
        if res.status_code == 403:
            reason = res.json().get("reason", "")
            print(f"Reason: {reason}")
            if "expired" in reason.lower():
                print("✅ Correctly blocked expired trial")
            else:
                print("❌ Blocked but reason was not 'expired'")
        else:
            print(f"❌ Expected 403 but got {res.status_code}")

        # 4. Test Success (Active)
        supabase.table("companies").update({"plan_status": "active"}).eq("id", company_id).execute()
        print("\nUpdated company to status=active")
        
        print("Testing active status...")
        res = requests.post(url, json=payload)
        print(f"Active Response: {res.status_code}")
        if res.status_code == 200:
            print("✅ Correctly allowed active account")
        elif res.status_code == 404:
            print("⚠️ Got 404 - might be due to non-existent demo user in company, but API screening passed if not 403")
        else:
            print(f"Response: {res.json()}")

        print("\nPLAN ENFORCEMENT VERIFICATION COMPLETE")

    except Exception as e:
        print(f"TEST FAILED: {e}")
    finally:
        # Cleanup
        supabase.table("companies").delete().eq("id", company_id).execute()
        print("Cleanup successful")

if __name__ == "__main__":
    test_plan_enforcement()
