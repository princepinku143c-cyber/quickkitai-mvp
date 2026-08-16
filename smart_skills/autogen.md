# AutoGen — Multi-Agent Conversations

**Famous for:** Conversational agents that talk through problems. Best for: debugging, planning, code generation.

## Overview
Extracted concept from the AutoGen framework, adapted as a QuickKitAI Smart Skill.

## Actions
- `create_conversable_agent(name, system)`
- `converse(agents, task, turns)`

## Usage
```python
from agents.framework_skills import AutoGen
skill = AutoGen()
result = skill.create_conversable_agent(...)
```

## Source Framework
AutoGen
