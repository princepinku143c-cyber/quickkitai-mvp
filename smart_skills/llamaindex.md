# LlamaIndex — Data Indexing & Retrieval

**Famous for:** Index documents and retrieve relevant context for RAG. Best for: knowledge bases, custom RAG.

## Overview
Extracted concept from the LlamaIndex framework, adapted as a QuickKitAI Smart Skill.

## Actions
- `index_documents(docs)`
- `query(question, top_k) → retrieve`

## Usage
```python
from agents.framework_skills import LlamaIndex
skill = LlamaIndex()
result = skill.index_documents(...)
```

## Source Framework
LlamaIndex
