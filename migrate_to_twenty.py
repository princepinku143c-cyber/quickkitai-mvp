#!/usr/bin/env python3
"""
Migrate QuickKitAI data to Twenty CRM via REST API.
Creates companies, people, opportunities and timeline activities.
Saves ID mappings and updates the SQLite DB.
"""

import sqlite3
import json
import urllib.request
import urllib.error
import sys
import os

BASE_URL = "https://twenty-mrsx.srv1836609.hstgr.cloud"
API_KEY = "eyJhbGciOiJFUzI1NiIsInR5cCI6IkpXVCIsImtpZCI6ImE0ODcxYzJjLTE3ODUtNGJlZi05ODAyLTQ3NDg4YTU3NWY3ZCJ9.eyJzdWIiOiI2ZDAzOWI5Yy1kNDNkLTQ0MWQtODJiYy05MDM0MjU3NmI5MGMiLCJ0eXBlIjoiQVBJX0tFWSIsIndvcmtzcGFjZUlkIjoiNmQwMzliOWMtZDQzZC00NDFkLTgyYmMtOTAzNDI1NzZiOTBjIiwiaWF0IjoxNzg0NDMwNTk1LCJleHAiOjQ5MzgwMzA1OTQsImp0aSI6IjdkY2QzNDQ0LWNlZWItNGJkYS1hN2MzLTk1Y2E5MzU0ZGI1ZCJ9.nxaNe6hhMaAPlrKS4jI1tknEcclAUA41pm9pT8MXnJR_aqgz6mC4EClijhEYlPTC_uhqH3oNGeKmkSXoOjdDvw"

HEADERS = {
    "Authorization": f"Bearer {API_KEY}",
    "Content-Type": "application/json",
}

DB_PATH = "/opt/data/quickkitai_mvp/quickkitai.db"
MAPPING_PATH = "/opt/data/quickkitai_mvp/config/twenty_migration_map.json"

# Stage mapping from QuickKitAI to Twenty CRM
STAGE_MAP = {
    "qualified": "SCREENING",
    "proposal": "PROPOSAL",
    "meeting": "MEETING",
    "new": "NEW",
    "open": "SCREENING",
}

def rest_get(endpoint):
    """Perform a REST GET request."""
    url = f"{BASE_URL}/rest/{endpoint}"
    req = urllib.request.Request(url, headers=HEADERS, method="GET")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        body = e.read().decode()[:500]
        print(f"  ERROR GET {url}: {e.code} {body}")
        return None
    except Exception as e:
        print(f"  ERROR GET {url}: {e}")
        return None

def rest_post(endpoint, data):
    """Perform a REST POST request.
    Twenty CRM REST API expects raw object fields, NOT wrapped in {"data": ...}.
    Response format: {"data": {"createXxx": {...record...}}}
    """
    url = f"{BASE_URL}/rest/{endpoint}"
    body = json.dumps(data).encode()
    req = urllib.request.Request(url, data=body, headers=HEADERS, method="POST")
    try:
        with urllib.request.urlopen(req, timeout=30) as resp:
            return json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        body = e.read().decode()[:1000]
        print(f"  ERROR POST {url}: {e.code} {body}")
        return None
    except Exception as e:
        print(f"  ERROR POST {url}: {e}")
        return None

def main():
    print("=" * 60)
    print("QuickKitAI → Twenty CRM Migration")
    print("=" * 60)

    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    c = conn.cursor()

    # Load existing Twenty CRM data
    print("\n[STEP 1] Checking existing Twenty CRM data...")
    
    existing_companies = rest_get("companies")
    existing_people = rest_get("people")
    existing_opps = rest_get("opportunities")
    
    existing_company_map = {}
    existing_person_map = {}
    
    if existing_companies and "data" in existing_companies:
        for obj_type, items in existing_companies["data"].items():
            for item in items:
                name = item["name"]
                # Only keep the first occurrence (earliest created) to avoid duplicates
                if name not in existing_company_map:
                    existing_company_map[name] = item["id"]
                    print(f"  Existing company: {name} -> {item['id']}")
    
    if existing_people and "data" in existing_people:
        for obj_type, items in existing_people["data"].items():
            for item in items:
                email = item.get("emails", {}).get("primaryEmail", "")
                name = f"{item.get('name',{}).get('firstName','')} {item.get('name',{}).get('lastName','')}".strip()
                # Only keep the first occurrence
                if email not in existing_person_map:
                    existing_person_map[email] = item["id"]
                    print(f"  Existing person: {name} <{email}> -> {item['id']}")

    # ID Maps
    company_twenty_ids = {}  # company_name -> twenty_id
    person_twenty_ids = {}   # email -> twenty_id
    deal_twenty_ids = {}     # (lead_id, deal_id) -> twenty_id
    activity_twenty_ids = [] # list of {activity_id, twenty_id}

    # ---- STEP 2: Create Companies ----
    print("\n[STEP 2] Creating companies...")
    companies_to_create = [
        {"name": "QuickKit Labs"},
        {"name": "QA Labs"},
        {"name": "Lockless Labs"},
    ]

    for comp in companies_to_create:
        name = comp["name"]
        if name in existing_company_map:
            cid = existing_company_map[name]
            print(f"  ✓ Already exists: {name} -> {cid}")
            company_twenty_ids[name] = cid
        else:
            print(f"  Creating company: {name}...", end=" ")
            result = rest_post("companies", comp)
            if result and "data" in result:
                for key, val in result["data"].items():
                    if isinstance(val, dict) and "id" in val:
                        cid = val["id"]
                        company_twenty_ids[name] = cid
                        print(f"OK -> {cid}")
                        break
            else:
                print("FAILED (see above)")
                # Try to re-fetch
                refreshed = rest_get("companies")
                if refreshed and "data" in refreshed:
                    for obj_type, items in refreshed["data"].items():
                        for item in items:
                            if item["name"] == name:
                                cid = item["id"]
                                company_twenty_ids[name] = cid
                                print(f"  Found after refresh: {name} -> {cid}")
                                break

    print(f"\n  Company ID Map: {json.dumps(company_twenty_ids, indent=2)}")

    # ---- STEP 3: Create People ----
    print("\n[STEP 3] Creating people...")
    people_to_create = [
        {"name": {"firstName": "Aman", "lastName": ""}, "emails": {"primaryEmail": "aman@example.com"}, "companyId": company_twenty_ids.get("QuickKit Labs")},
        {"name": {"firstName": "Timeline Test", "lastName": ""}, "emails": {"primaryEmail": "timeline-test@example.com"}, "companyId": company_twenty_ids.get("QA Labs")},
        {"name": {"firstName": "Memory Fix Test", "lastName": ""}, "emails": {"primaryEmail": "memory-fix@example.com"}, "companyId": company_twenty_ids.get("Lockless Labs")},
    ]

    for person in people_to_create:
        email = person["emails"]["primaryEmail"]
        name = person["name"]["firstName"]
        if email in existing_person_map:
            pid = existing_person_map[email]
            print(f"  ✓ Already exists: {name} <{email}> -> {pid}")
            person_twenty_ids[email] = pid
        else:
            print(f"  Creating person: {name} <{email}>...", end=" ")
            result = rest_post("people", person)
            if result and "data" in result:
                for key, val in result["data"].items():
                    if isinstance(val, dict) and "id" in val:
                        pid = val["id"]
                        person_twenty_ids[email] = pid
                        print(f"OK -> {pid}")
                        break
            else:
                print("FAILED (see above)")
                # Try re-fetch
                refreshed = rest_get("people")
                if refreshed and "data" in refreshed:
                    for obj_type, items in refreshed["data"].items():
                        for item in items:
                            item_email = item.get("emails", {}).get("primaryEmail", "")
                            if item_email == email:
                                pid = item["id"]
                                person_twenty_ids[email] = pid
                                print(f"  Found after refresh: {name} <{email}> -> {pid}")
                                break

    print(f"\n  Person ID Map: {json.dumps(person_twenty_ids, indent=2)}")

    # ---- STEP 4: Create Opportunities/Deals ----
    print("\n[STEP 4] Creating opportunities/deals...")

    # Get all deals from DB
    c.execute("SELECT * FROM deals ORDER BY deal_id")
    deals = c.fetchall()

    for deal in deals:
        d = dict(deal)
        lead_id = d["lead_id"]
        deal_id = d["deal_id"]
        value = d["value"]
        stage = STAGE_MAP.get(d["pipeline_stage"], "SCREENING")
        probability = d["probability"]

        # Look up which company/lead this deal belongs to
        c.execute("SELECT * FROM leads WHERE lead_id = ?", (lead_id,))
        lead = dict(c.fetchone())
        company_name = lead["company"]
        person_email = lead["email"]
        person_name = lead["name"]

        company_id = company_twenty_ids.get(company_name)
        person_id = person_twenty_ids.get(person_email)

        opp_name = f"{company_name} - Deal #{deal_id}"
        
        # Amount in micros (amountMicros = dollars * 1_000_000)
        amount_micros = int(value * 1_000_000)

        opp_data = {
            "name": opp_name,
            "amount": {
                "amountMicros": amount_micros,
                "currencyCode": "USD"
            },
            "stage": stage,
            "companyId": company_id,
            "pointOfContactId": person_id,
        }

        print(f"  Creating opp: {opp_name} (${value}, {stage})...", end=" ")
        result = rest_post("opportunities", opp_data)
        if result and "data" in result:
            for key, val in result["data"].items():
                if isinstance(val, dict) and "id" in val:
                    oid = val["id"]
                    deal_twenty_ids[(lead_id, deal_id)] = oid
                    print(f"OK -> {oid}")
                    break
        else:
            # Try refreshing
            print("FAILED (trying refresh)...")
            refreshed = rest_get("opportunities")
            found = False
            if refreshed and "data" in refreshed:
                for obj_type, items in refreshed["data"].items():
                    for item in items:
                        if item["name"] == opp_name:
                            oid = item["id"]
                            deal_twenty_ids[(lead_id, deal_id)] = oid
                            print(f"  Found after refresh: {opp_name} -> {oid}")
                            found = True
                            break
            if not found:
                print(f"  WARNING: Could not find/create opportunity for deal #{deal_id}")

    print(f"\n  Deal ID Map: {json.dumps({str(k): v for k, v in deal_twenty_ids.items()}, indent=2)}")

    # ---- STEP 5: Create Timeline Activity Entries ----
    print("\n[STEP 5] Creating timeline activity entries...")

    # Get all activities from DB
    c.execute("SELECT * FROM activities ORDER BY activity_id")
    activities = c.fetchall()

    created_count = 0
    for activity in activities:
        a = dict(activity)
        activity_id = a["activity_id"]
        lead_id = a["lead_id"]
        activity_type = a["activity_type"]
        channel = a.get("channel", "")
        message = a.get("message", "")
        outcome = a.get("outcome", "")
        timestamp = a.get("timestamp", "")

        # Map activity type to a readable timeline name
        timeline_name = f"{activity_type}.{channel}" if channel else activity_type
        
        # Find the person and deal IDs for this activity
        c.execute("SELECT * FROM leads WHERE lead_id = ?", (lead_id,))
        lead = dict(c.fetchone())
        person_email = lead["email"]
        person_id = person_twenty_ids.get(person_email)

        # Find deals for this lead - use the first deal related to this activity
        # Activities were created in order, so find the deal created closest to this activity's timestamp
        matching_deal_id = None
        for (ld, dd), oid in sorted(deal_twenty_ids.items()):
            if ld == lead_id:
                matching_deal_id = oid

        # Build properties from activity data
        properties = {
            "activity_type": activity_type,
            "channel": channel or "",
            "outcome": outcome or "",
        }
        if message:
            properties["message"] = message

        # Determine target based on activity type
        timeline_data = {
            "name": timeline_name,
            "happensAt": timestamp,
            "properties": properties,
        }

        # Link to the appropriate target
        if activity_type in ("deal_created",):
            if matching_deal_id:
                timeline_data["targetOpportunityId"] = matching_deal_id
        elif activity_type in ("lead_created", "lead_sync", "stage_change"):
            timeline_data["targetPersonId"] = person_id
        else:
            # outreach, reply, followup_created etc.
            timeline_data["targetPersonId"] = person_id

        print(f"  Creating timeline: [{activity_id}] {timeline_name} @ {timestamp[:19]}...", end=" ")
        result = rest_post("timelineActivities", timeline_data)
        if result and "data" in result:
            for key, val in result["data"].items():
                if isinstance(val, dict) and "id" in val:
                    tid = val["id"]
                    activity_twenty_ids.append({"activity_id": activity_id, "twenty_id": tid})
                    created_count += 1
                    print(f"OK -> {tid}")
                    break
        else:
            print("FAILED")

    print(f"\n  Created {created_count}/{len(activities)} timeline activities")

    # ---- STEP 6: Save Mapping File ----
    print("\n[STEP 6] Saving record ID mapping...")

    mapping = {
        "migration_timestamp": "2026-07-19T00:00:00+00:00",
        "companies": {name: cid for name, cid in company_twenty_ids.items()},
        "people": {email: pid for email, pid in person_twenty_ids.items()},
        "opportunities": {f"lead_{ld}_deal_{dd}": oid for (ld, dd), oid in deal_twenty_ids.items()},
        "timeline_activities": activity_twenty_ids,
    }

    os.makedirs(os.path.dirname(MAPPING_PATH), exist_ok=True)
    with open(MAPPING_PATH, "w") as f:
        json.dump(mapping, f, indent=2)
    print(f"  Saved mapping to {MAPPING_PATH}")

    # ---- STEP 7: Update SQLite DB with Twenty CRM IDs ----
    print("\n[STEP 7] Updating QuickKitAI DB with Twenty CRM IDs...")

    # Add twenty_crm_id columns if they don't exist
    try:
        c.execute("ALTER TABLE companies ADD COLUMN twenty_crm_id TEXT")
    except sqlite3.OperationalError:
        pass  # Column already exists
    try:
        c.execute("ALTER TABLE leads ADD COLUMN twenty_crm_person_id TEXT")
    except sqlite3.OperationalError:
        pass
    try:
        c.execute("ALTER TABLE deals ADD COLUMN twenty_crm_opportunity_id TEXT")
    except sqlite3.OperationalError:
        pass
    try:
        c.execute("ALTER TABLE activities ADD COLUMN twenty_crm_timeline_id TEXT")
    except sqlite3.OperationalError:
        pass

    # Create companies table if needed
    c.execute("""CREATE TABLE IF NOT EXISTS companies (
        company_id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT,
        twenty_crm_id TEXT
    )""")

    # Insert company names and IDs
    for name, cid in company_twenty_ids.items():
        c.execute("INSERT OR REPLACE INTO companies (name, twenty_crm_id) VALUES (?, ?)",
                  (name, cid))
        # Also update leads table if company name matches
        c.execute("UPDATE leads SET twenty_crm_person_id = ? WHERE company = ?",
                  (cid, name))

    # Update leads with person IDs
    for email, pid in person_twenty_ids.items():
        c.execute("UPDATE leads SET twenty_crm_person_id = ? WHERE email = ?",
                  (pid, email))

    # Update deals with opportunity IDs
    for (lead_id, deal_id), oid in deal_twenty_ids.items():
        c.execute("UPDATE deals SET twenty_crm_opportunity_id = ? WHERE deal_id = ? AND lead_id = ?",
                  (oid, deal_id, lead_id))

    # Update activities with timeline IDs
    for entry in activity_twenty_ids:
        c.execute("UPDATE activities SET twenty_crm_timeline_id = ? WHERE activity_id = ?",
                  (entry["twenty_id"], entry["activity_id"]))

    conn.commit()
    print("  ✓ DB updated successfully")

    # ---- FINAL SUMMARY ----
    conn.close()
    print("\n" + "=" * 60)
    print("MIGRATION SUMMARY")
    print("=" * 60)
    print(f"  Companies created/verified: {len(company_twenty_ids)}")
    print(f"  People created/verified:    {len(person_twenty_ids)}")
    print(f"  Opportunities created:      {len(deal_twenty_ids)}")
    print(f"  Timeline activities created: {created_count}")
    print(f"  Mapping saved to:           {MAPPING_PATH}")
    print(f"\n  Record ID Mapping:")
    print(json.dumps(mapping, indent=2))
    print("=" * 60)

if __name__ == "__main__":
    main()
