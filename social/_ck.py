import sqlite3
con = sqlite3.connect("/opt/data/quickkitai_mvp/social/cdp_profile/Default/Cookies")
cur = con.cursor()
cur.execute("SELECT host_key,name FROM cookies WHERE host_key LIKE '%x.com%' ORDER BY host_key")
rows = cur.fetchall()
print("x.com cookie names:")
auth = [r for r in rows if 'auth' in r[1].lower() or r[1] in ('twid', 'ct0')]
for r in rows:
    print("   ", r[0], r[1])
print("AUTH/SESSION cookies:", [r[1] for r in auth] or "NONE -> NOT LOGGED IN")
con.close()
