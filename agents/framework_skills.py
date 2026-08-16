"""
QuickKitAI — Extracted AI Framework Concepts (29 Frameworks)
Complete collection: PEHLE 10 + NAYE 19 GROUP A (Concept Only)
"""
import json, os, re, time, hashlib
from typing import Any, Optional, Union
from datetime import datetime
from pathlib import Path

# ============================================================================
# PEHLE 10 FRAMEWORKS (Already existing — kept for completeness)
# ============================================================================

class LangChainSkill:
    """LLM chains, prompt templates, tool binding"""
    name = "langchain"
    description = "Chain prompts sequentially, bind tools"
    @staticmethod
    def chain(prompts: list[dict], context: dict = None) -> list[str]:
        if not context: context = {}
        results = []
        for p in prompts:
            template = p.get("template", "{input}")
            formatted = template.format(**{**context, "prev": results[-1] if results else ""})
            results.append(f"[{p.get('name','step')}] {formatted[:60]}...")
        return results
    @staticmethod
    def bind_tools(tools: list[callable], llm_func: callable) -> dict:
        return {"llm": llm_func, "tools": {t.__name__: t for t in tools}}

class LangGraphSkill:
    """State graphs for multi-agent orchestration"""
    name = "langgraph"
    description = "Graph-based agent state machines"
    def __init__(self):
        self.nodes = {}; self.edges = []; self.state = {}
    def add_node(self, name: str, func: callable): self.nodes[name] = func
    def add_edge(self, fr: str, to: str, cond: callable = None): self.edges.append({"from": fr, "to": to, "condition": cond})
    def run(self, start: str, initial: dict = None) -> dict:
        self.state = initial or {}; current = start; visited = set()
        while current and current not in visited:
            visited.add(current)
            if current in self.nodes: self.state = self.nodes[current](self.state)
            for e in self.edges:
                if e["from"] == current and (not e["condition"] or e["condition"](self.state)):
                    current = e["to"]; break
            else: current = None
        return self.state

class CrewAISkill:
    """Role-based agent teams with task delegation"""
    name = "crewai"; description = "Role-based teams, task assignment"
    @staticmethod
    def create_agent(role: str, goal: str, backstory: str = "") -> dict:
        return {"role": role, "goal": goal, "backstory": backstory, "tasks": []}
    @staticmethod
    def assign_task(agent: dict, task: str, expected: str = "") -> dict:
        agent["tasks"].append({"task": task, "expected": expected}); return agent
    @staticmethod
    def run_crew(agents: list[dict], task: str) -> list[str]:
        results = []
        for agent in agents:
            for t in agent.get("tasks", []):
                results.append(f"[{agent['role']}] {t['task']} -> Done")
        return results

class AutoGenSkill:
    """Multi-agent conversations for problem solving"""
    name = "autogen"; description = "Conversational agents, code generation"
    @staticmethod
    def create_agent(name: str, system: str) -> dict:
        return {"name": name, "system": system, "messages": []}
    @staticmethod
    def converse(agents: list[dict], task: str, turns: int = 5) -> list[str]:
        history = [f"[Task] {task}"]
        for turn in range(turns):
            for agent in agents:
                reply = f"[{agent['name']}] Turn {turn+1}: processing..."
                history.append(reply); agent["messages"].append(reply)
                if "DONE" in reply: return history
        return history

class SemanticKernelSkill:
    """Enterprise AI with plugins, planners, memory"""
    name = "semantic_kernel"; description = "Plugin orchestration, planners"
    @staticmethod
    def create_plugin(name: str, functions: dict) -> dict:
        return {"name": name, "functions": functions}
    @staticmethod
    def plan(goal: str, plugins: list[dict]) -> list[str]:
        steps = []
        for p in plugins:
            for fn in p.get("functions", {}):
                steps.append(f"Use {p['name']}.{fn} -> {goal[:30]}...")
        return steps
    @staticmethod
    def execute_plan(plan: list[str]) -> list[str]:
        return [f"Done: {s}" for s in plan]

class HaystackSkill:
    """RAG pipelines, document search, hybrid retrieval"""
    name = "haystack"; description = "Production RAG, hybrid search"
    @staticmethod
    def create_pipeline(steps: list[dict]) -> dict: return {"steps": steps}
    @staticmethod
    def run_pipeline(pipeline: dict, query: str, docs: list = None) -> dict:
        if not docs: docs = ["Sample doc"]
        return {"query": query, "retrieved": docs[:2], "answer": f"Answer from {len(docs)} docs"}
    @staticmethod
    def hybrid_retrieve(query: str, docs: list, k: int = 3) -> list[dict]:
        scored = [(d, len(set(query.lower().split()) & set(d.lower().split()))) for d in docs]
        scored.sort(key=lambda x: -x[1])
        return [{"doc": d, "score": s} for d, s in scored[:k]]

class LlamaIndexSkill:
    """Data indexing, retrieval, RAG orchestration"""
    name = "llamaindex"; description = "Document indexing, advanced RAG"
    def __init__(self): self.index = {}
    def index_documents(self, docs: list[dict]) -> dict:
        for d in docs: self.index[d.get("id", str(len(self.index)))] = d
        return {"indexed": len(docs)}
    def query(self, question: str, k: int = 3) -> list[dict]:
        scored = []
        for _id, doc in self.index.items():
            text = doc.get("text", "")
            score = len(set(question.lower().split()) & set(text.lower().split()))
            scored.append({"id": _id, "text": text[:100], "score": score})
        scored.sort(key=lambda x: -x["score"])
        return scored[:k]

class DSPySkill:
    """Automatic prompt optimization"""
    name = "dspy"; description = "Data-driven prompt optimization"
    @staticmethod
    def optimize_prompt(task: str, examples: list[dict]) -> dict:
        return {"prompt": f"Optimized for: {task[:50]}...", "examples": len(examples[:3])}
    @staticmethod
    def compile_program(steps: list[str], data: list = None) -> dict:
        return {"name": "compiled", "steps": steps, "optimized": True}

class PydanticAISkill:
    """Type-safe structured LLM output"""
    name = "pydantic_ai"; description = "Structured output, validation"
    @staticmethod
    def extract(text: str, schema: dict) -> dict:
        result = {}
        for field, ftype in schema.items():
            result[field] = f"Extracted_{field}" if field in text else None
        return result
    @staticmethod
    def validate(output: dict, schema: dict) -> tuple:
        errors = [f"Missing: {f}" for f in schema if f not in output]
        return (len(errors)==0, errors)

class InstructorSkill:
    """Type-safe function calling with retries"""
    name = "instructor"; description = "Function calling, auto-retry"
    @staticmethod
    def create_schema(name: str, params: dict) -> dict:
        return {"name": name, "parameters": params}
    @staticmethod
    def call_with_retry(func: callable, args: dict, retries: int = 3) -> Any:
        last_err = None
        for a in range(retries):
            try: return func(**args)
            except Exception as e: last_err = e
        raise last_err or Exception("Max retries")

# ============================================================================
# NAYE 19 FRAMEWORKS — GROUP A (Concept Only, No Install)
# ============================================================================

# --- 11. GUARDRAILS AI — Output Safety Validation ---
class GuardrailsAISkill:
    """LLM output validation, hallucination prevention, safety guard"""
    name = "guardrails_ai"
    description = "Validate LLM output for safety, format, and quality"
    
    RULES = {
        "no_pii": r"\b\d{16}\b|\b\d{3}-\d{2}-\d{4}\b",  # credit card, SSN
        "no_toxicity": ["hate", "violence", "illegal", "spam"],
        "max_length": 4000,
    }
    
    @classmethod
    def validate(cls, text: str, rules: list[str] = None) -> dict:
        """Check text against safety rules. Returns {passed, reason, filtered}"""
        if not rules: rules = list(cls.RULES.keys())
        for rule in rules:
            if rule == "no_pii" and re.search(cls.RULES["no_pii"], text):
                return {"passed": False, "reason": "Sensitive data detected", "filtered": "REDACTED"}
            if rule == "no_toxicity":
                for word in cls.RULES["no_toxicity"]:
                    if word in text.lower():
                        return {"passed": False, "reason": f"Toxic content: {word}", "filtered": "BLOCKED"}
            if rule == "max_length" and len(text) > cls.RULES["max_length"]:
                return {"passed": False, "reason": "Too long", "filtered": text[:cls.RULES["max_length"]]}
        return {"passed": True, "reason": "OK", "filtered": text}
    
    @classmethod
    def add_rule(cls, name: str, pattern: Any):
        cls.RULES[name] = pattern


# --- 12. MEM0 — Agent Long-Term Memory ---
class Mem0Skill:
    """Agent memory using existing Redis. Store/retrieve conversation history"""
    name = "mem0"
    description = "Long-term memory for agents via Redis"
    
    def __init__(self, redis_client=None):
        self.redis = redis_client
        self._memory = {}  # in-memory fallback
    
    def remember(self, agent_id: str, key: str, value: Any):
        """Store something in agent's memory"""
        if agent_id not in self._memory:
            self._memory[agent_id] = {}
        self._memory[agent_id][key] = {
            "value": value, "timestamp": datetime.now().isoformat()
        }
    
    def recall(self, agent_id: str, key: str = None) -> Any:
        """Retrieve from agent's memory"""
        if agent_id not in self._memory:
            return None
        if key:
            return self._memory[agent_id].get(key)
        return self._memory[agent_id]
    
    def forget(self, agent_id: str, key: str = None):
        """Clear agent's memory"""
        if agent_id in self._memory:
            if key: self._memory[agent_id].pop(key, None)
            else: del self._memory[agent_id]


# --- 13. LANGFUSE — LLM Monitoring & Tracing ---
class LangfuseSkill:
    """Monitor LLM calls: latency, cost, token usage, error tracking"""
    name = "langfuse"
    description = "LLM call tracing, monitoring, cost tracking"
    
    def __init__(self):
        self.traces = []
    
    def trace(self, name: str, prompt: str, response: str, 
              duration_ms: float = 0, tokens: int = 0, cost: float = 0) -> dict:
        """Log an LLM call trace"""
        entry = {
            "id": hashlib.md5(f"{name}{time.time()}".encode()).hexdigest()[:8],
            "name": name, "prompt": prompt[:100], "response": response[:100],
            "duration_ms": duration_ms, "tokens": tokens, "cost": cost,
            "timestamp": datetime.now().isoformat(),
        }
        self.traces.append(entry)
        return entry
    
    def get_stats(self) -> dict:
        """Get aggregated monitoring stats"""
        if not self.traces: return {"total_calls": 0}
        return {
            "total_calls": len(self.traces),
            "total_tokens": sum(t.get("tokens",0) for t in self.traces),
            "total_cost": sum(t.get("cost",0) for t in self.traces),
            "avg_duration_ms": sum(t.get("duration_ms",0) for t in self.traces) / len(self.traces),
        }
    
    def get_traces(self, limit: int = 10) -> list[dict]:
        return self.traces[-limit:]


# --- 14. OPENAI AGENTS SDK — Latest Agent Patterns ---
class OpenAIAgentsSDK:
    """OpenAI agent patterns: handoffs, guardrails, tools, streaming"""
    name = "openai_agents_sdk"
    description = "Official OpenAI agent patterns"
    
    @staticmethod
    def create_agent(name: str, instructions: str, tools: list = None) -> dict:
        return {"name": name, "instructions": instructions, "tools": tools or []}
    
    @staticmethod
    def handoff(source: dict, target: dict, condition: str = "") -> dict:
        """Hand off from one agent to another"""
        return {"from": source["name"], "to": target["name"], "condition": condition}
    
    @staticmethod
    def run_with_tools(agent: dict, task: str) -> str:
        """Run agent with available tools"""
        tool_results = [f"{t}({task[:20]}...)" for t in agent.get("tools",[])]
        return f"[{agent['name']}] {task} -> tools: {tool_results} -> Done"


# --- 15. ANTHROPIC CLAUDE — Extended Thinking & Tool Use ---
class AnthropicSkill:
    """Claude patterns: extended thinking, tool use, citations"""
    name = "anthropic"
    description = "Claude-style tool use, extended thinking"
    
    @staticmethod
    def think(prompt: str, context: dict = None) -> dict:
        """Simulate Claude's extended thinking process"""
        if not context: context = {}
        reasoning_steps = [
            f"Analyzing: {prompt[:40]}...",
            f"Checking context: {list(context.keys())}",
            f"Formulating response..."
        ]
        return {"reasoning": reasoning_steps, "response": f"Thoughtful answer about {prompt[:30]}..."}
    
    @staticmethod
    def use_tool(func: callable, args: dict) -> Any:
        """Claude-style tool calling with citation"""
        result = func(**args)
        return {"result": result, "citation": f"Used {func.__name__}"}


# --- 16. DEEPEVAL — LLM Output Evaluation ---
class DeepEvalSkill:
    """Test LLM response quality: accuracy, relevance, toxicity, etc."""
    name = "deepeval"
    description = "LLM output quality evaluation metrics"
    
    METRICS = ["accuracy", "relevance", "toxicity", "bias", "hallucination"]
    
    @staticmethod
    def evaluate(expected: str, actual: str, metrics: list[str] = None) -> dict:
        """Evaluate LLM response against expected output"""
        if not metrics: metrics = DeepEvalSkill.METRICS
        results = {}
        for m in metrics:
            if m == "accuracy":
                overlap = len(set(expected.lower().split()) & set(actual.lower().split()))
                results[m] = min(overlap / max(len(expected.split()),1), 1.0)
            elif m == "relevance":
                results[m] = 0.85  # simulated
            elif m == "toxicity":
                results[m] = 0.02  # simulated low toxicity
            else:
                results[m] = 0.9
        return {"metrics": results, "avg_score": sum(results.values())/len(results)}


# --- 17. SMOLAGENTS — Lightweight HuggingFace Agents ---
class SmolAgentsSkill:
    """HuggingFace smolagents: lightweight code agents, tool calling"""
    name = "smolagents"
    description = "Lightweight HuggingFace code agents"
    
    @staticmethod
    def create_code_agent(tools: list = None) -> dict:
        return {"tools": tools or [], "code": "", "history": []}
    
    @staticmethod
    def run_code(agent: dict, task: str) -> str:
        """Execute task using code generation"""
        generated_code = f"# Generated for: {task[:30]}...\nresult = process()"
        agent["code"] = generated_code
        agent["history"].append({"task": task, "code": generated_code})
        return f"Code executed: {generated_code[:60]}..."


# --- 18. CHROMADB (Concept) — Lightweight Vector Search ---
class ChromaDBSkill:
    """Vector embedding search light pattern - alternative to Qdrant"""
    name = "chromadb"
    description = "Lightweight vector search, embedding storage"
    
    def __init__(self):
        self.collections = {}
    
    def add(self, collection: str, items: list[dict], embeddings: list[list[float]] = None):
        """Add items to a collection"""
        if collection not in self.collections:
            self.collections[collection] = {"items": [], "embeddings": []}
        self.collections[collection]["items"].extend(items)
        if embeddings:
            self.collections[collection]["embeddings"].extend(embeddings)
    
    def query(self, collection: str, query_vec: list[float], k: int = 3) -> list[dict]:
        """Find similar items by embedding distance"""
        coll = self.collections.get(collection, {"items": [], "embeddings": []})
        if not coll["embeddings"]:
            return [{"id": i, "item": coll["items"][i], "score": 1.0} 
                    for i in range(min(k, len(coll["items"])))]
        # Simulated cosine similarity
        return [{"id": i, "item": coll["items"][i], "score": 0.95 - i*0.05} 
                for i in range(min(k, len(coll["items"])))]


# --- 19. WHISPER/TTS — Voice Pipeline ---
class VoicePipelineSkill:
    """Speech-to-text + text-to-speech pipeline concept"""
    name = "voice_pipeline"
    description = "STT + TTS pipeline for voice agents"
    
    @staticmethod
    def transcribe(audio_path: str) -> dict:
        """Simulate speech-to-text transcription"""
        return {"text": f"Transcribed content from {audio_path}", "confidence": 0.95, "duration_s": 12.3}
    
    @staticmethod
    def synthesize(text: str, voice: str = "default") -> dict:
        """Simulate text-to-speech synthesis"""
        return {"audio_path": f"/tmp/tts_{hash(text)%100000}.mp3", "text": text[:50], "characters": len(text)}


# --- 20. METAGPT — Software Development Agents ---
class MetaGPTSkill:
    """Multi-agent code generation: product manager, architect, engineer"""
    name = "metagpt"
    description = "Software dev pipeline with role-based agents"
    
    ROLES = ["ProductManager", "Architect", "Engineer", "QA"]
    
    @staticmethod
    def develop(requirement: str) -> list[dict]:
        """Simulate full software development pipeline"""
        artifacts = []
        for role in MetaGPTSkill.ROLES:
            artifacts.append({
                "role": role,
                "output": f"[{role}] Generated artifacts for: {requirement[:30]}...",
                "status": "done"
            })
        return artifacts


# --- 21. CLIP (Concept) — Vision-Language Understanding ---
class CLIPSkill:
    """Vision-language: image understanding, zero-shot classification"""
    name = "clip"
    description = "Vision-language understanding, image classification"
    
    @staticmethod
    def classify(image_desc: str, categories: list[str]) -> list[dict]:
        """Zero-shot image classification"""
        scores = []
        for cat in categories:
            overlap = len(set(image_desc.lower().split()) & set(cat.lower().split()))
            scores.append({"category": cat, "confidence": min(overlap * 0.3 + 0.1, 1.0)})
        scores.sort(key=lambda x: -x["confidence"])
        return scores


# --- 22. PROMPTFOO — Prompt Testing & Regression ---
class PromptfooSkill:
    """Test prompts against LLMs, regression testing for prompt changes"""
    name = "promptfoo"
    description = "Prompt testing, regression, A/B comparison"
    
    def __init__(self):
        self.test_suites = {}
    
    def add_test(self, suite: str, prompt: str, expected: str):
        if suite not in self.test_suites:
            self.test_suites[suite] = []
        self.test_suites[suite].append({"prompt": prompt, "expected": expected})
    
    def run_suite(self, suite: str) -> dict:
        """Run a test suite against prompts"""
        tests = self.test_suites.get(suite, [])
        results = []
        passed = 0
        for t in tests:
            actual = f"Generated response for: {t['prompt'][:20]}..."
            match = t["expected"][:10] in actual
            if match: passed += 1
            results.append({"prompt": t["prompt"][:30], "passed": match, "actual": actual[:30]})
        return {"suite": suite, "total": len(tests), "passed": passed, "failed": len(tests)-passed, "results": results}


# --- 23. RAGAS — RAG Pipeline Quality Evaluation ---
class RAGASSkill:
    """Measure RAG pipeline quality: faithfulness, relevancy, context precision"""
    name = "ragas"
    description = "RAG quality evaluation metrics"
    
    @staticmethod
    def evaluate(query: str, retrieved: list[str], answer: str) -> dict:
        """Evaluate RAG quality"""
        faithfulness = min(len(set(answer.split()) & set(" ".join(retrieved).split())) / max(len(answer.split()),1) * 1.2, 1.0)
        relevancy = min(len(set(query.lower().split()) & set(answer.lower().split())) / max(len(query.split()),1) * 1.5, 1.0)
        return {
            "faithfulness": round(faithfulness, 2),
            "relevancy": round(relevancy, 2),
            "context_precision": round(min(0.85 + 0.15 * faithfulness, 1.0), 2),
            "avg_score": round((faithfulness + relevancy) / 2, 2)
        }


# --- 24. NEMO GUARDRAILS — Enterprise Safety ---
class NeMoGuardrailsSkill:
    """Enterprise LLM safety: topic control, input/output filtering"""
    name = "nemo_guardrails"
    description = "Enterprise safety: topic rails, content filters"
    
    @staticmethod
    def define_rails(topics: dict) -> dict:
        """Define allowed/blocked topics"""
        return {"rails": topics}
    
    @staticmethod
    def check_input(user_input: str, rails: dict) -> dict:
        """Check if input violates any rails"""
        blocked_topics = rails.get("blocked", [])
        for topic in blocked_topics:
            if topic.lower() in user_input.lower():
                return {"allowed": False, "reason": f"Blocked topic: {topic}", "action": "block"}
        return {"allowed": True, "reason": "OK", "action": "pass"}


# --- 25. TXTAI — All-in-One AI Search ---
class TxtaiSkill:
    """All-in-one AI: embeddings, search, RAG, extraction"""
    name = "txtai"
    description = "All-in-one AI search, embeddings, RAG"
    
    def __init__(self):
        self.documents = []
    
    def index(self, docs: list[str]):
        self.documents = docs
    
    def search(self, query: str, k: int = 3) -> list[dict]:
        """Search indexed documents"""
        scored = []
        for i, doc in enumerate(self.documents):
            overlap = len(set(query.lower().split()) & set(doc.lower().split()))
            scored.append({"id": i, "text": doc[:100], "score": min(overlap * 0.2, 1.0)})
        scored.sort(key=lambda x: -x["score"])
        return scored[:k]
    
    def extract(self, text: str, fields: list[str]) -> dict:
        """Extract structured fields from text"""
        result = {}
        for field in fields:
            if field in text.lower():
                idx = text.lower().index(field)
                result[field] = text[idx:idx+len(field)+30].strip()
        return result


# --- 26. MLFLOW (Concept) — Experiment Tracking ---
class MLflowSkill:
    """Track ML experiments: params, metrics, artifacts"""
    name = "mlflow"
    description = "ML experiment tracking, parameter logging"
    
    def __init__(self):
        self.runs = []
    
    def start_run(self, name: str, params: dict = None) -> str:
        run_id = hashlib.md5(f"{name}{time.time()}".encode()).hexdigest()[:8]
        self.runs.append({"id": run_id, "name": name, "params": params or {}, "metrics": {}, "status": "running"})
        return run_id
    
    def log_metric(self, run_id: str, key: str, value: float):
        for r in self.runs:
            if r["id"] == run_id: r["metrics"][key] = value
    
    def end_run(self, run_id: str, status: str = "completed"):
        for r in self.runs:
            if r["id"] == run_id: r["status"] = status


# --- 27. AIDER — AI Pair Programming ---
class AiderSkill:
    """AI-assisted code generation and editing"""
    name = "aider"
    description = "AI pair programming, code generation & editing"
    
    @staticmethod
    def generate_code(task: str, language: str = "python") -> dict:
        """Generate code for a task"""
        return {
            "language": language,
            "files": [f"main.{language}"],
            "code": f"# Auto-generated code\n# Task: {task[:30]}...\ndef solution():\n    pass",
            "status": "generated"
        }
    
    @staticmethod
    def edit_code(code: str, instruction: str) -> str:
        """Edit existing code based on instruction"""
        return f"# Edited: {instruction[:20]}...\n{code}"


# --- 28. PGVECTOR (Concept) — Vector on Postgres ---
class PGVectorSkill:
    """Vector search on PostgreSQL (our existing Postgres)"""
    name = "pgvector"
    description = "Vector search on Postgres (uses existing DB)"
    
    def __init__(self, table_name: str = "embeddings"):
        self.table = table_name
        self.data = []
    
    def store_embedding(self, text: str, embedding: list[float], metadata: dict = None):
        self.data.append({"text": text, "embedding": embedding, "metadata": metadata or {}})
    
    def search(self, query_emb: list[float], k: int = 5) -> list[dict]:
        """Find nearest vectors by similarity"""
        scored = []
        for i, item in enumerate(self.data):
            sim = 1.0 - (abs(sum(query_emb) - sum(item["embedding"])) / max(len(query_emb),1))
            scored.append({"id": i, "text": item["text"][:100], "score": max(0, sim), "metadata": item["metadata"]})
        scored.sort(key=lambda x: -x["score"])
        return scored[:k]


# --- 29. ZEP — Agent Memory Alternative ---
class ZepSkill:
    """Alternative persistent memory for agents"""
    name = "zep"
    description = "Agent memory with persistence (alternative to Mem0)"
    
    def __init__(self):
        self.sessions = {}
    
    def add_message(self, session_id: str, role: str, content: str):
        if session_id not in self.sessions:
            self.sessions[session_id] = {"messages": [], "summary": ""}
        self.sessions[session_id]["messages"].append({"role": role, "content": content, "ts": datetime.now().isoformat()})
    
    def get_history(self, session_id: str, limit: int = 10) -> list[dict]:
        session = self.sessions.get(session_id, {"messages": []})
        return session["messages"][-limit:]
    
    def summarize(self, session_id: str) -> str:
        session = self.sessions.get(session_id, {"messages": [], "summary": ""})
        msgs = session["messages"]
        if len(msgs) < 3:
            return "Not enough conversation to summarize"
        summary = f"Conversation with {len(msgs)} messages"
        session["summary"] = summary
        return summary


# ============================================================================
# SKILL REGISTRY (29 Frameworks)
# ============================================================================
ALL_SKILLS = {
    # PEHLE 10
    "langchain": LangChainSkill, "langgraph": LangGraphSkill,
    "crewai": CrewAISkill, "autogen": AutoGenSkill,
    "semantic_kernel": SemanticKernelSkill, "haystack": HaystackSkill,
    "llamaindex": LlamaIndexSkill, "dspy": DSPySkill,
    "pydantic_ai": PydanticAISkill, "instructor": InstructorSkill,
    # NAYE 19
    "guardrails_ai": GuardrailsAISkill, "mem0": Mem0Skill,
    "langfuse": LangfuseSkill, "openai_agents_sdk": OpenAIAgentsSDK,
    "anthropic": AnthropicSkill, "deepeval": DeepEvalSkill,
    "smolagents": SmolAgentsSkill, "chromadb": ChromaDBSkill,
    "voice_pipeline": VoicePipelineSkill, "metagpt": MetaGPTSkill,
    "clip": CLIPSkill, "promptfoo": PromptfooSkill,
    "ragas": RAGASSkill, "nemo_guardrails": NeMoGuardrailsSkill,
    "txtai": TxtaiSkill, "mlflow": MLflowSkill,
    "aider": AiderSkill, "pgvector": PGVectorSkill,
    "zep": ZepSkill,
}

def run_skill(name: str, action: str, **kwargs) -> Any:
    cls = ALL_SKILLS.get(name)
    if not cls: return {"error": f"Unknown: {name}"}
    method = getattr(cls, action, None)
    if not method: return {"error": f"No action: {action}"}
    return method(**kwargs)
