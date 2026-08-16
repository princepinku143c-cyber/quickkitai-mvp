import pytest
from smart_skills.skills.promptfoo_skill import PromptfooSkill


def test_promptfoo_suite():
    s = PromptfooSkill()
    r = s.add_test("suite1", "p", "e")
    assert r.success is True
    r2 = s.run_suite("suite1")
    assert r2.success is True
