# Semantic Kernel — Enterprise AI Patterns

**Famous for:** Plugin-based AI orchestration with planners and memory. Best for: enterprise automation.

## Overview
Extracted concept from the Semantic Kernel framework, adapted as a QuickKitAI Smart Skill.

## Actions
- `create_plugin(name, functions)`
- `plan(goal, plugins)`
- `execute_plan(plan)`

## Usage
```python
from agents.framework_skills import SemanticKernel
skill = SemanticKernel()
result = skill.create_plugin(...)
```

## Source Framework
Semantic Kernel
