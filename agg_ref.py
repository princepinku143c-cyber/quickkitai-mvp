#!/usr/bin/env python3
"""
Agg/Ref (Aggregate + Refine) - LangGraph 2-stage pipeline
Stage 1: N agents generate drafts (parallel)
Stage 2: 1 aggregator refines into final
Free models via LiteLLM.
"""
import os
from langgraph.graph import StateGraph, END
from typing import TypedDict, List
import litellm
from litellm import completion

class State(TypedDict):
    topic: str
    drafts: List[str]
    final: str

def generate_drafts(state: State):
    topic = state["topic"]
    models = ["groq/llama3-8b-8192", "together/llama-3-8b"]
    drafts = []
    for m in models:
        try:
            r = completion(model=m, messages=[{"role":"user","content":f"Draft about: {topic}"}], max_tokens=200)
            drafts.append(r.choices[0].message.content)
        except:
            drafts.append("")
    return {"drafts": drafts}

def refine(state: State):
    combined = "\n---\n".join(state["drafts"])
    try:
        r = completion(model="groq/llama3-8b-8192",
            messages=[{"role":"user","content":f"Refine into final:\n{combined}"}], max_tokens=300)
        return {"final": r.choices[0].message.content}
    except Exception as e:
        return {"final": f"REFINE_ERR: {e}"}

# Build graph
g = StateGraph(State)
g.add_node("generate", generate_drafts)
g.add_node("refine", refine)
g.add_edge("generate", "refine")
g.add_edge("refine", END)
g.add_edge("__start__", "generate")
app = g.compile()

if __name__ == "__main__":
    topic = "How AI agents help small business automate"
    result = app.invoke({"topic": topic, "drafts": [], "final": ""})
    print("=== Agg/Ref Final ===")
    print(result["final"][:300])
