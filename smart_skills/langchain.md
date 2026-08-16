# LangChain — LLM Chains & Prompt Templates

**Famous for:** Chain prompts sequentially, bind tools, use prompt templates. Best for: multi-step LLM workflows.

## Overview
Extracted concept from the LangChain framework, adapted as a QuickKitAI Smart Skill.

## Actions
- `chain(prompts, context) → chain prompts`
- `bind_tools(tools, llm) → tool binding`

## Usage
```python
from agents.framework_skills import LangChain
skill = LangChain()
result = skill.chain(...)
```

## Source Framework
LangChain
