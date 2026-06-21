#!/usr/bin/env python3
"""Read Feishu Bitable via Chrome cookies — exports data for TalentMatch import"""
import subprocess, json, sys, urllib.parse
import requests

import os

APP_TOKEN = os.environ.get("BITABLE_APP_TOKEN", "")
TABLE_ID = os.environ.get("BITABLE_TABLE_ID", "")
VIEW_ID = os.environ.get("BITABLE_VIEW_ID", "")
BASE_URL = os.environ.get("BITABLE_BASE_URL", "")

def get_cookies() -> str:
    """Get cookies from Chrome via osascript"""
    script = '''
    tell application "Google Chrome"
        tell window 1
            tell active tab
                execute javascript "document.cookie"
            end tell
        end tell
    end tell
    '''
    result = subprocess.run(["osascript", "-e", script], capture_output=True, text=True)
    return result.stdout.strip()

def read_records(cookies: str, page_size: int = 100, page_token: str = "") -> dict:
    """Read records from Feishu bitable API"""
    url = f"{BASE_URL}/space/api/bitable/v1/apps/{APP_TOKEN}/tables/{TABLE_ID}/records"
    params = {"page_size": page_size, "view_id": VIEW_ID}
    if page_token:
        params["page_token"] = page_token
    url = url + "?" + urllib.parse.urlencode(params)
    
    csrf = ""
    for part in cookies.split("; "):
        if "_csrf_token=" in part and not part.startswith("swp_"):
            csrf = part.split("=", 1)[1]
            break
    
    headers = {
        "Cookie": cookies,
        "Content-Type": "application/json",
        "Referer": f"{BASE_URL}/wiki/{APP_TOKEN}",
    }
    if csrf:
        headers["x-csrf-token"] = csrf
    
    resp = requests.get(url, headers=headers, timeout=30)
    return resp.json() if resp.status_code == 200 else {"error": resp.status_code, "body": resp.text[:300]}

def main():
    cookies = get_cookies()
    if not cookies:
        print("ERROR: No cookies from Chrome")
        sys.exit(1)
    print(f"Cookies: {len(cookies)} chars\n")
    
    all_records = []
    page_token = ""
    page = 1
    
    while True:
        print(f"--- Page {page} ---")
        data = read_records(cookies, page_size=100, page_token=page_token)
        
        if "error" in data:
            print(f"Error: {data}")
            break
        
        if data.get("code") != 0:
            print(f"API error: {data.get('msg', data)}")
            break
        
        records = data.get("data", {}).get("items", [])
        print(f"Got {len(records)} records")
        
        if records:
            all_records.extend(records)
            if page == 1:
                print(f"Sample: {json.dumps(records[0].get('fields', {}), ensure_ascii=False, indent=2)[:500]}")
        
        has_more = data.get("data", {}).get("has_more", False)
        page_token = data.get("data", {}).get("page_token", "")
        if not has_more or not page_token:
            break
        page += 1
    
    print(f"\nTotal: {len(all_records)} records")
    out = f"/Users/ashley/Documents/简历的工作信息/bitable_gold_pool.json"
    with open(out, "w", encoding="utf-8") as f:
        json.dump(all_records, f, ensure_ascii=False, indent=2)
    print(f"Saved to {out}")

if __name__ == "__main__":
    main()
