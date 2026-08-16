"""Smart Skill: crewai - lightweight role-based task execution."""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from smart_skills.skill_base import SmartSkill, SkillMetadata, SkillResult


class CrewAISkill(SmartSkill):
    metadata = SkillMetadata(
        name="crewai",
        version="1.0.0",
        description="Role-based teams, task assignment, crew execution",
        requires_models=["openai/chat"],
    )

    def __init__(self) -> None:
        super().__init__()
        self._agents: Dict[str, Dict[str, Any]] = {}
        self._tasks: List[Dict[str, Any]] = []
        self._results: List[Dict[str, Any]] = []

    def create_agent(self, role: str, goal: str) -> SkillResult:
        def _op() -> Dict[str, Any]:
            agent_id = f"agent_{len(self._agents) + 1}"
            self._agents[agent_id] = {
                "role": str(role),
                "goal": str(goal),
                "tasks_assigned": 0,
                "completed": 0,
            }
            return {"agent_id": agent_id, "role": role, "total_agents": len(self._agents)}

        return self._execute_with_retry("create_agent", _op)

    def assign_task(self, agent_id: str, task: str, priority: int = 3) -> SkillResult:
        def _op() -> Dict[str, Any]:
            if agent_id not in self._agents:
                return {"ok": False, "error": f"agent not found: {agent_id}"}
            item = {
                "task_id": f"task_{len(self._tasks) + 1}",
                "agent_id": agent_id,
                "task": str(task),
                "priority": int(priority),
                "status": "assigned",
            }
            self._tasks.append(item)
            self._agents[agent_id]["tasks_assigned"] += 1
            return item

        return self._execute_with_retry("assign_task", _op)

    def run_crew(self) -> SkillResult:
        def _op() -> Dict[str, Any]:
            executed = []
            for item in self._tasks:
                if item["status"] != "assigned":
                    continue
                agent = self._agents.get(item["agent_id"], {})
                task_text = item["task"].lower()
                result_text = f"completed by {agent.get('role', item['agent_id'])}"
                executed.append(
                    {
                        "task_id": item["task_id"],
                        "agent_id": item["agent_id"],
                        "result": result_text,
                    }
                )
                item["status"] = "done"
                agent["completed"] = agent.get("completed", 0) + 1
            status = "done" if len(executed) == len(self._tasks) else "partial"
            return {
                "executed": executed,
                "count": len(executed),
                "agents": dict(self._agents),
                "status": status,
            }

        return self._execute_with_retry("run_crew", _op)

    def status(self) -> SkillResult:
        def _op() -> Dict[str, Any]:
            total = len(self._tasks)
            done = sum(1 for t in self._tasks if t.get("status") == "done")
            return {
                "agents": len(self._agents),
                "tasks_total": total,
                "tasks_done": done,
                "tasks_pending": total - done,
            }

        return self._execute_with_retry("status", _op)
