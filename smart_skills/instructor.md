# Instructor — Type-Safe Function Calling

**Famous for:** Function calling with automatic retries and validation. Best for: reliable LLM tool use.

## Overview
Extracted concept from the Instructor framework, adapted as a QuickKitAI Smart Skill.

## Actions
- `create_function_schema(name, params)`
- `call_with_retry(func, args, retries)`

## Usage
```python
from agents.framework_skills import Instructor
skill = Instructor()
result = skill.create_function_schema(...)
```

## Source Framework
Instructor
