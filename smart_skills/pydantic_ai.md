# Pydantic AI — Structured LLM Output

**Famous for:** Type-safe structured output from LLMs with validation. Best for: data extraction, API integration.

## Overview
Extracted concept from the Pydantic AI framework, adapted as a QuickKitAI Smart Skill.

## Actions
- `extract_structured(text, schema)`
- `validate_output(output, schema)`

## Usage
```python
from agents.framework_skills import PydanticAI
skill = PydanticAI()
result = skill.extract_structured(...)
```

## Source Framework
Pydantic AI
