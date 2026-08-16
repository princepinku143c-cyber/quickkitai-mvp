#!/usr/bin/env python3
"""Explore PostgreSQL - try different credentials"""
import psycopg2

# Try different user/db combos
configs = [
    ("quickkitai", "quickkitai", "quickkitai_secure_2026"),
    ("quickkitai", "quickkitai", "n8n_secret_password_2026"),
    ("n8n", "n8n", "quickkitai_secure_2026"),
    ("n8n", "quickkitai", "quickkitai_secure_2026"),
    ("quickkitai", "n8n", "quickkitai_secure_2026"),
    ("postgres", "quickkitai", "quickkitai_secure_2026"),
    ("postgres", "postgres", "quickkitai"),
]

for user, dbname, pw in configs:
    try:
        conn = psycopg2.connect(
            host='200.97.174.111', port=5432,
            user=user, password=pw, dbname=dbname, connect_timeout=3
        )
        cur = conn.cursor()
        cur.execute("SELECT current_database(), current_user, version()")
        row = cur.fetchone()
        print(f"✅ Connected! user={user} db={dbname} pw={pw}")
        print(f"   DB: {row[0]}, User: {row[1]}")
        print(f"   Version: {row[2][:60]}")
        
        # List tables
        cur.execute("SELECT table_name FROM information_schema.tables WHERE table_schema='public' ORDER BY table_name")
        tables = cur.fetchall()
        print(f"   Tables ({len(tables)}):")
        for t in tables[:10]:
            cur.execute(f"SELECT COUNT(*) FROM {t[0]}")
            cnt = cur.fetchone()[0]
            print(f"     - {t[0]}: {cnt} rows")
        if len(tables) > 10:
            print(f"     ... and {len(tables)-10} more")
        
        conn.close()
        break
    except Exception as e:
        print(f"❌ user={user} db={dbname}: {str(e)[:70]}")
