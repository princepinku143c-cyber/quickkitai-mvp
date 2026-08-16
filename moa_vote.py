#!/usr/bin/env python3
"""
MoA (Mixture of Agents) - LiteLLM multi-model voting
Free models via LiteLLM router. No billing.
"""
import os, litellm
from litellm import completion

# Free models (LiteLLM supports 100+)
MODELS = [
    "deepseek/deepseek-chat",  # free tier via OpenRouter/etc
    "groq/llama3-8b-8192",     # free
    "together/llama-3-8b",     # free
]

def vote(prompt):
    responses = []
    for m in MODELS:
        try:
            r = completion(model=m, messages=[{"role":"user","content":prompt}], max_tokens=300)
            responses.append(r.choices[0].message.content)
            print(f"[{m}]: OK")
        except Exception as e:
            print(f"[{m}]: ERR {e}")
    # Aggregate: pick longest valid
    valid = [x for x in responses if x]
    if not valid:
        return "ALL_FAILED"
    return max(valid, key=len)

if __name__ == "__main__":
    p = "Best free AI agent platform for small business?"
    print("=== MoA Vote ===")
    result = vote(p)
    print(f"\nFINAL: {result[:200]}")
