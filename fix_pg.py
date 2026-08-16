from pathlib import Path
path = Path('/opt/data/quickkitai_mvp/docker-compose.yml')
text = path.read_text()
old = 'postgres://twenty:***@twenty-db:5432/twenty'
new = 'postgres://twenty:twenty_secure_2026@twenty-db:5432/twenty'
if old not in text:
    print('NOT_FOUND')
else:
    path.write_text(text.replace(old, new, 1))
    print('PATCHED')
