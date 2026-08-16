# DSPy — LLM Program Optimization

**Famous for:** Automatically optimize prompts with few-shot examples. Best for: prompt engineering automation.

## Overview
Extracted concept from the DSPy framework, adapted as a QuickKitAI Smart Skill.

## Actions
- `optimize_prompt(task, examples) → optimal prompt`
- `compile_program(steps)`

## Usage
```python
from agents.framework_skills import DSPy
skill = DSPy()
result = skill.optimize_prompt(...)
```

## Source Framework
DSPy
