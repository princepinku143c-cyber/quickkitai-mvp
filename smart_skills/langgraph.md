# LangGraph — State Machine Agent Orchestration

**Famous for:** Graph-based agent workflows with state management and conditional edges. Best for: complex agent orchestration.

## Overview
Extracted concept from the LangGraph framework, adapted as a QuickKitAI Smart Skill.

## Actions
- `add_node(name, func)`
- `add_edge(from, to, condition)`
- `run(start, state) → execute graph`

## Usage
```python
from agents.framework_skills import LangGraph
skill = LangGraph()
result = skill.add_node(...)
```

## Source Framework
LangGraph
