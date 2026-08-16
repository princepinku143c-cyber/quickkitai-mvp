import pytest
from smart_skills.skills.langchain_skill import LangChainSkill


def test_langchain_chain():
    s = LangChainSkill()
    result = s.chain([{"template": "x={input}"}], {"input": "hello"})
    assert result.success is True


def test_langchain_bind():
    s = LangChainSkill()
    result = s.bind_tools([{}])
    assert result.success is True
