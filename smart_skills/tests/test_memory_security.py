import pytest
from smart_skills.skills.mem0_skill import Mem0Skill
from smart_skills.skills.zep_skill import ZepSkill


def test_mem0_remember():
    s = Mem0Skill()
    r = s.remember("agent-1", "key1", "value1", ttl=10)
    assert r.success is True
    r2 = s.recall("agent-1", "key1")
    assert r2.success is True


def test_zep_messages():
    s = ZepSkill()
    r = s.add_message("s1", "user", "hello")
    assert r.success is True
    r2 = s.get_history("s1", 10)
    assert r2.success is True
