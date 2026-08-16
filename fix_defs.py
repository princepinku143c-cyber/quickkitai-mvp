#!/usr/bin/env python3
import re
p="/opt/data/quickkitai_mvp/agent_manager.py"
s=open(p).read()
# Fix the malformed AGENT_DEFINITIONS line (]] = [ moved down)
s=re.sub(r'AGENT_DEFINITIONS: list\[dict\[str, Any,\s*(\]\]) = \[', r'AGENT_DEFINITIONS: list[dict[str, Any]] = [', s, count=1)
open(p,"w").write(s)
import ast; ast.parse(s); print("SYNTAX_OK")
print("FIXED_RANK:", s.count('rank_tracker'))
