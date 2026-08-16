import pytest
from smart_skills.skills.langgraph_skill import LangGraphSkill
from smart_skills.skills.crewai_skill import CrewAISkill
from smart_skills.skills.autogen_skill import AutoGenSkill


@pytest.mark.parametrize("klass, name", [
    (LangGraphSkill, "langgraph"),
    (CrewAISkill, "crewai"),
    (AutoGenSkill, "autogen"),
])
def test_core_skills(klass, name):
    s = klass()
    assert s.metadata.name == name
    h = s.health_check()
    assert h["status"] == "ok"
