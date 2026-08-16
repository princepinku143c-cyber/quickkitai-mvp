#!/usr/bin/env python3
"""Verify migration results"""
import sqlite3

conn = sqlite3.connect('/opt/data/quickkitai_mvp/quickkitai.db')
conn.row_factory = sqlite3.Row
c = conn.cursor()

# Check columns
for table in ['leads', 'deals', 'activities']:
    c.execute(f"PRAGMA table_info({table})")
    cols = [dict(r) for r in c.fetchall() if 'twenty' in str(r)]
    print(f"=== {table} twenty columns ===")
    for col in cols:
        print(f"  {col['name']} ({col['type']})")

# Check leads with Twenty IDs
print("\n=== Leads with Twenty IDs ===")
c.execute('SELECT lead_id, name, company, email, twenty_crm_person_id FROM leads')
for r in c.fetchall():
    print(dict(r))

# Check deals with Twenty IDs
print("\n=== Deals with Twenty IDs ===")
c.execute('SELECT deal_id, lead_id, value, pipeline_stage, twenty_crm_opportunity_id FROM deals')
for r in c.fetchall():
    print(dict(r))

# Check activities with Twenty IDs
print("\n=== Activities with Twenty IDs (sample) ===")
c.execute('SELECT activity_id, lead_id, activity_type, twenty_crm_timeline_id FROM activities WHERE twenty_crm_timeline_id IS NOT NULL LIMIT 10')
for r in c.fetchall():
    print(dict(r))

c.execute('SELECT COUNT(*) FROM activities WHERE twenty_crm_timeline_id IS NOT NULL')
count = c.fetchone()[0]
print(f"\nTotal activities with Twenty IDs: {count}")

conn.close()
print("\n✓ Verification complete")
