# Haystack — RAG & Document Search

**Famous for:** Production RAG pipelines with hybrid retrieval. Best for: document QA, search systems.

## Overview
Extracted concept from the Haystack framework, adapted as a QuickKitAI Smart Skill.

## Actions
- `create_pipeline(steps)`
- `run_pipeline(pipeline, query)`
- `hybrid_retrieve(query, docs)`

## Usage
```python
from agents.framework_skills import Haystack
skill = Haystack()
result = skill.create_pipeline(...)
```

## Source Framework
Haystack
