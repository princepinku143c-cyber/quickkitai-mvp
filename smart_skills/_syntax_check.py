import ast
from pathlib import Path

for path in [
    Path("/opt/data/quickkitai_mvp/smart_skills/skills/haystack_skill.py"),
    Path("/opt/data/quickkitai_mvp/smart_skills/skills/llamaindex_skill.py"),
    Path("/opt/data/quickkitai_mvp/smart_skills/skills/chromadb_skill.py"),
    Path("/opt/data/quickkitai_mvp/smart_skills/skills/pgvector_skill.py"),
    Path("/opt/data/quickkitai_mvp/smart_skills/skills/txtai_skill.py"),
]:
    ast.parse(path.read_text())
    print(path.name, "syntax ok")
