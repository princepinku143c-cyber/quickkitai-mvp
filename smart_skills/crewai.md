# CrewAI — Role-Based Agent Teams

**Famous for:** Assign roles, goals, and tasks to agents in a crew. Best for: team-based task automation.

## Overview
Extracted concept from the CrewAI framework, adapted as a QuickKitAI Smart Skill.

## Actions
- `create_agent(role, goal)`
- `assign_task(agent, task)`
- `run_crew(agents, task)`

## Usage
```python
from agents.framework_skills import CrewAI
skill = CrewAI()
result = skill.create_agent(...)
```

## Source Framework
CrewAI
