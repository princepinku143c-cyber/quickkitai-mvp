import json

import pytest
from smart_skills.skills.semantic_kernel_skill import SemanticKernelSkill
from smart_skills.skills.haystack_skill import HaystackSkill
from smart_skills.skills.llamaindex_skill import LlamaIndexSkill
from smart_skills.skills.dspy_skill import DSPySkill
from smart_skills.skills.pydantic_ai_skill import PydanticAISkill
from smart_skills.skills.instructor_skill import InstructorSkill
from smart_skills.skills.guardrails_ai_skill import GuardrailsAISkill
from smart_skills.skills.mem0_skill import Mem0Skill
from smart_skills.skills.langfuse_skill import LangfuseSkill
from smart_skills.skills.openai_agents_sdk_skill import OpenAIAgentsSDKSkill
from smart_skills.skills.anthropic_skill import AnthropicSkill
from smart_skills.skills.deepeval_skill import DeepEvalSkill
from smart_skills.skills.smolagents_skill import SmolAgentsSkill
from smart_skills.skills.chromadb_skill import ChromaDBSkill
from smart_skills.skills.voice_pipeline_skill import VoicePipelineSkill
from smart_skills.skills.metagpt_skill import MetaGPTSkill
from smart_skills.skills.clip_skill import CLIPSkill
from smart_skills.skills.promptfoo_skill import PromptfooSkill
from smart_skills.skills.ragas_skill import RAGASSkill
from smart_skills.skills.nemo_guardrails_skill import NeMoGuardrailsSkill
from smart_skills.skills.txtai_skill import TxtaiSkill
from smart_skills.skills.mlflow_skill import MLflowSkill
from smart_skills.skills.aider_skill import AiderSkill
from smart_skills.skills.pgvector_skill import PGVectorSkill
from smart_skills.skills.zep_skill import ZepSkill
from smart_skills.skills.google_adk_skill import GoogleADKSkill
from smart_skills.skills.microsoft_agent_framework_skill import MicrosoftAgentFrameworkSkill
from smart_skills.skills.aeo_ranking_skill import AEORankingSkill
from smart_skills.skills.key_router_skill import KeyRouterSkill


SKILLS = [
    (SemanticKernelSkill, "semantic_kernel"),
    (HaystackSkill, "haystack"),
    (LlamaIndexSkill, "llamaindex"),
    (DSPySkill, "dspy"),
    (PydanticAISkill, "pydantic_ai"),
    (InstructorSkill, "instructor"),
    (GuardrailsAISkill, "guardrails_ai"),
    (Mem0Skill, "mem0"),
    (LangfuseSkill, "langfuse"),
    (OpenAIAgentsSDKSkill, "openai_agents_sdk"),
    (AnthropicSkill, "anthropic"),
    (DeepEvalSkill, "deepeval"),
    (SmolAgentsSkill, "smolagents"),
    (ChromaDBSkill, "chromadb"),
    (VoicePipelineSkill, "voice_pipeline"),
    (MetaGPTSkill, "metagpt"),
    (CLIPSkill, "clip"),
    (PromptfooSkill, "promptfoo"),
    (RAGASSkill, "ragas"),
    (NeMoGuardrailsSkill, "nemo_guardrails"),
    (TxtaiSkill, "txtai"),
    (MLflowSkill, "mlflow"),
    (AiderSkill, "aider"),
    (PGVectorSkill, "pgvector"),
    (ZepSkill, "zep"),
    (GoogleADKSkill, "google_adk"),
    (MicrosoftAgentFrameworkSkill, "microsoft_agent_framework"),
    (AEORankingSkill, "aeo_ranking"),
    (KeyRouterSkill, "key_router"),
]


@pytest.mark.parametrize("klass, name", SKILLS)
def test_skill_instantiation(klass, name):
    s = klass()
    assert s.metadata.name == name
    h = s.health_check()
    assert h["status"] == "ok"


class TestDSPySkill:
    def test_register_prompt(self):
        skill = DSPySkill()
        out = skill.register_prompt("t1", "Return {{result}} for {{input}}.", ["input", "result"])
        assert out["name"] == "t1"
        assert "id" in out

    def test_predict_fills_inputs(self):
        skill = DSPySkill()
        skill.register_prompt("t1", "Answer {{question}} concisely.", ["question"])
        txt = skill.predict("t1", question="What is 2+2?")
        assert txt == "Answer What is 2+2? concisely."

    def test_optimize_returns_best(self):
        skill = DSPySkill()
        skill.register_prompt("v1", "Be specific about {{topic}} and reasons.", ["topic"])
        skill.register_prompt("v2", "If input contains {{topic}}, output must include {{reason}}.", ["topic", "reason"])
        examples = [{"inputs": {"topic": "p", "reason": "r"}}]
        out = skill.optimize({"inputs": ["topic", "reason"]}, examples)
        assert out["signature"]["optimized_prompt_name"] == "v2"
        assert out["best_prompt"]
        assert "best_score" in out

