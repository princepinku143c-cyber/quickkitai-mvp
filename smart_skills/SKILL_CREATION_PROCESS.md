# Smart Skill Creation Process (Permanent Guide)
> Created: 2026-07-24 17:42
> Applies to: ALL new skill additions to smart_skills/skills/

## The 15-Step Rule
After this skill runs, every new skill must pass all 15 steps before merging or delivery.

1. **REQUIREMENT**: Fetch exact methods, inputs, outputs from user/spec; no fuzzy scope

2. **SELECT_CATEGORY**: Classify: agent|retrieval|eval|safety|tools|memory|observability|experiment|devops|other

3. **SKILL_SKELETON**: Create `smart_skills/skills/<name>_skill.py` inheriting SmartSkill

4. **REUSE_HELPERS**: Import security, memory_backend, metrics, config — do NOT reimplement

5. **IMPL_METHODS**: Write all requested methods with typed return dicts only

6. **SINGLE_OP_WRAPPING**: Wrap each public method body in `_run` + execute_with_retry/execute_now

7. **NO_HEAVY_LIBS**: Forbid pip installs; if needed, use stdlib or ship fallback impl

8. **TOOL_REGISTRY**: For tool-style skills, use keyword-matching; document tool schema

9. **STATE_RECOMPUTE**: Mutable state methods must recompute derived values, never keep stale caches

10. **METRICS_HOOK**: Call record_call(skill=..., action=..., success=...) on real paths

11. **ERROR_RETURN**: On failure return typed dict: {ok:False, error:str}; never raise outside skill

12. **TEST_ADD**: Add tests in `smart_skills/tests/test_remaining_skills.py` via parametrize, or dedicated file

13. **PYTEST_RUN**: Run `pytest smart_skills/tests/ -q`; all must pass

14. **FIX_BUGS**: Fix failures immediately; rerun until green

15. **PACKAGE_UPDATE**: Retar `smart_skills/` to `smart_skills_rewritten.tar.gz`; update PDF report

## Test Rule
Every parametrized entry in SKILLS list inside `test_remaining_skills.py` must PASS on `pytest`.

## Delivery Rule
Update assets in this order:
1. Code file `skills/<name>_skill.py`
2. Tests in `tests/`
3. tar.gz package
4. PDF report with full code listing
