#!/usr/bin/env python3
"""
Task Agent - Advanced task queue with scheduling, dependencies, retries
"""
import asyncio
import json
import sqlite3
import uuid
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
from enum import Enum
import httpx

DB_PATH = "/opt/data/quickkitai_mvp/analytics.db"
AGENT_MANAGER_URL = "http://127.0.0.1:8087"

class TaskStatus(Enum):
    PENDING = "pending"
    SCHEDULED = "scheduled"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"
    CANCELLED = "cancelled"
    RETRYING = "retrying"

class TaskPriority(Enum):
    CRITICAL = 1
    HIGH = 2
    NORMAL = 3
    LOW = 4

@dataclass
class Task:
    id: str
    name: str
    agent: str
    event_type: str
    payload: dict
    priority: int = 3
    status: str = "pending"
    depends_on: List[str] = None
    retry_count: int = 0
    max_retries: int = 3
    scheduled_at: str = None
    created_at: str = None
    started_at: str = None
    completed_at: str = None
    error: str = None
    result: dict = None
    
    def __post_init__(self):
        if self.depends_on is None:
            self.depends_on = []
        if self.created_at is None:
            self.created_at = datetime.now().isoformat()
        if self.id is None:
            self.id = str(uuid.uuid4())[:8]

class TaskAgent:
    def __init__(self):
        self.init_db()
        self.running = False
    
    def init_db(self):
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id TEXT PRIMARY KEY,
                name TEXT,
                agent TEXT,
                event_type TEXT,
                payload TEXT,
                priority INTEGER,
                status TEXT,
                depends_on TEXT,
                retry_count INTEGER DEFAULT 0,
                max_retries INTEGER DEFAULT 3,
                scheduled_at TEXT,
                created_at TEXT,
                started_at TEXT,
                completed_at TEXT,
                error TEXT,
                result TEXT
            )
        """)
        c.execute("""
            CREATE TABLE IF NOT EXISTS task_templates (
                id TEXT PRIMARY KEY,
                name TEXT,
                agent TEXT,
                event_type TEXT,
                payload_template TEXT,
                priority INTEGER,
                description TEXT
            )
        """)
        c.execute("""
            CREATE TABLE IF NOT EXISTS scheduled_jobs (
                id TEXT PRIMARY KEY,
                name TEXT,
                task_template_id TEXT,
                cron_expression TEXT,
                next_run TEXT,
                enabled INTEGER DEFAULT 1,
                created_at TEXT
            )
        """)
        conn.commit()
        conn.close()
    
    def create_task(self, task: Task) -> Task:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("""
            INSERT INTO tasks (id, name, agent, event_type, payload, priority, status, depends_on, retry_count, max_retries, scheduled_at, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (task.id, task.name, task.agent, task.event_type, json.dumps(task.payload), task.priority, task.status,
              json.dumps(task.depends_on), task.retry_count, task.max_retries, task.scheduled_at, task.created_at))
        conn.commit()
        conn.close()
        return task
    
    def get_task(self, task_id: str) -> Optional[Task]:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        c.execute("SELECT * FROM tasks WHERE id = ?", (task_id,))
        row = c.fetchone()
        conn.close()
        if row:
            return Task(**dict(row))
        return None
    
    def update_task(self, task: Task):
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("""
            UPDATE tasks SET status=?, started_at=?, completed_at=?, error=?, result=?, retry_count=?
            WHERE id=?
        """, (task.status, task.started_at, task.completed_at, task.error, json.dumps(task.result) if task.result else None, task.retry_count, task.id))
        conn.commit()
        conn.close()
    
    def get_pending_tasks(self, limit: int = 50) -> List[Task]:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        c.execute("""
            SELECT * FROM tasks 
            WHERE status IN ('pending', 'scheduled', 'retrying')
            AND (scheduled_at IS NULL OR scheduled_at <= ?)
            ORDER BY priority, created_at
            LIMIT ?
        """, (datetime.now().isoformat(), limit))
        rows = c.fetchall()
        conn.close()
        return [Task(**dict(row)) for row in rows]
    
    def get_tasks_by_status(self, status: str, limit: int = 100) -> List[Task]:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        c.execute("SELECT * FROM tasks WHERE status = ? ORDER BY created_at DESC LIMIT ?", (status, limit))
        rows = c.fetchall()
        conn.close()
        return [Task(**dict(row)) for row in rows]
    
    def get_all_tasks(self, limit: int = 100) -> List[Task]:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        c.execute("SELECT * FROM tasks ORDER BY created_at DESC LIMIT ?", (limit,))
        rows = c.fetchall()
        conn.close()
        return [Task(**dict(row)) for row in rows]
    
    def check_dependencies(self, task: Task) -> bool:
        """Check if all dependencies are completed"""
        if not task.depends_on:
            return True
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        placeholders = ",".join("?" * len(task.depends_on))
        c.execute(f"SELECT COUNT(*) FROM tasks WHERE id IN ({placeholders}) AND status != 'completed'", task.depends_on)
        count = c.fetchone()[0]
        conn.close()
        return count == 0
    
    async def execute_task(self, task: Task) -> dict:
        """Execute task via Agent Manager"""
        task.status = TaskStatus.RUNNING.value
        task.started_at = datetime.now().isoformat()
        self.update_task(task)
        
        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                resp = await client.post(f"{AGENT_MANAGER_URL}/tasks", json={
                    "agent": task.agent,
                    "event": task.event_type,
                    "payload": task.payload,
                    "priority": task.priority
                })
                result = resp.json()
            
            task.status = TaskStatus.COMPLETED.value
            task.completed_at = datetime.now().isoformat()
            task.result = result
            self.update_task(task)
            
            # Record analytics
            await self.record_task_completion(task, success=True)
            
            return {"status": "completed", "result": result}
        
        except Exception as e:
            task.error = str(e)
            if task.retry_count < task.max_retries:
                task.retry_count += 1
                task.status = TaskStatus.RETRYING.value
                # Exponential backoff
                delay = 2 ** task.retry_count * 60  # 2, 4, 8 minutes
                task.scheduled_at = (datetime.now() + timedelta(seconds=delay)).isoformat()
                self.update_task(task)
                
                await self.record_task_completion(task, success=False)
                return {"status": "retrying", "retry_in": delay, "error": str(e)}
            else:
                task.status = TaskStatus.FAILED.value
                task.completed_at = datetime.now().isoformat()
                self.update_task(task)
                await self.record_task_completion(task, success=False)
                return {"status": "failed", "error": str(e)}
    
    async def record_task_completion(self, task: Task, success: bool):
        """Send completion event to analytics"""
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                await client.post(f"{AGENT_MANAGER_URL}/tasks/analytics", json={
                    "event": "analytics.task_completed" if success else "analytics.task_failed",
                    "payload": {
                        "agent": task.agent,
                        "event_type": task.event_type,
                        "duration_ms": 0,  # Would calculate from start/end
                        "priority": task.priority,
                        "task_id": task.id
                    },
                    "priority": 2
                })
        except:
            pass
    
    def create_template(self, name: str, agent: str, event_type: str, payload_template: dict, priority: int = 3, description: str = "") -> str:
        template_id = str(uuid.uuid4())[:8]
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("""
            INSERT INTO task_templates (id, name, agent, event_type, payload_template, priority, description)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (template_id, name, agent, event_type, json.dumps(payload_template), priority, description))
        conn.commit()
        conn.close()
        return template_id
    
    def get_templates(self) -> List[dict]:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        c.execute("SELECT * FROM task_templates")
        rows = c.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    
    def create_scheduled_job(self, name: str, task_template_id: str, cron_expression: str) -> str:
        job_id = str(uuid.uuid4())[:8]
        # Calculate next run (simplified - would use croniter in production)
        next_run = (datetime.now() + timedelta(hours=1)).isoformat()
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("""
            INSERT INTO scheduled_jobs (id, name, task_template_id, cron_expression, next_run, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (job_id, name, task_template_id, cron_expression, next_run, datetime.now().isoformat()))
        conn.commit()
        conn.close()
        return job_id
    
    def get_scheduled_jobs(self) -> List[dict]:
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        c.execute("SELECT * FROM scheduled_jobs WHERE enabled = 1")
        rows = c.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    
    def cancel_task(self, task_id: str) -> bool:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("UPDATE tasks SET status = 'cancelled' WHERE id = ? AND status IN ('pending', 'scheduled', 'retrying')", (task_id,))
        affected = c.rowcount
        conn.commit()
        conn.close()
        return affected > 0

# ============================================================
# AGENT ENTRY POINT
# ============================================================
async def handle_event(event: str, payload: dict) -> dict:
    agent = TaskAgent()
    
    if event == "task.create":
        task = Task(
            id=payload.get("id"),
            name=payload.get("name", "Untitled Task"),
            agent=payload.get("agent"),
            event_type=payload.get("event_type"),
            payload=payload.get("payload", {}),
            priority=payload.get("priority", 3),
            depends_on=payload.get("depends_on", []),
            max_retries=payload.get("max_retries", 3),
            scheduled_at=payload.get("scheduled_at")
        )
        if not task.agent or not task.event_type:
            return {"error": "agent and event_type required"}
        created = agent.create_task(task)
        return {"task_id": created.id, "status": "created"}
    
    elif event == "task.get":
        task_id = payload.get("task_id")
        if not task_id:
            return {"error": "task_id required"}
        task = agent.get_task(task_id)
        if not task:
            return {"error": "Task not found"}
        return {"task": asdict(task)}
    
    elif event == "task.list":
        status = payload.get("status")
        limit = payload.get("limit", 50)
        if status:
            tasks = agent.get_tasks_by_status(status, limit)
        else:
            tasks = agent.get_all_tasks(limit)
        return {"tasks": [asdict(t) for t in tasks]}
    
    elif event == "task.execute":
        task_id = payload.get("task_id")
        if not task_id:
            return {"error": "task_id required"}
        task = agent.get_task(task_id)
        if not task:
            return {"error": "Task not found"}
        if task.status not in ["pending", "scheduled", "retrying", "failed"]:
            return {"error": f"Cannot execute task in status: {task.status}"}
        if not agent.check_dependencies(task):
            return {"error": "Dependencies not met"}
        result = await agent.execute_task(task)
        return result
    
    elif event == "task.cancel":
        task_id = payload.get("task_id")
        if not task_id:
            return {"error": "task_id required"}
        success = agent.cancel_task(task_id)
        return {"cancelled": success}
    
    elif event == "task.template.create":
        name = payload.get("name")
        agent_name = payload.get("agent")
        event_type = payload.get("event_type")
        payload_template = payload.get("payload_template", {})
        priority = payload.get("priority", 3)
        description = payload.get("description", "")
        if not name or not agent_name or not event_type:
            return {"error": "name, agent, event_type required"}
        template_id = agent.create_template(name, agent_name, event_type, payload_template, priority, description)
        return {"template_id": template_id}
    
    elif event == "task.template.list":
        return {"templates": agent.get_templates()}
    
    elif event == "task.schedule.create":
        name = payload.get("name")
        template_id = payload.get("template_id")
        cron_expr = payload.get("cron_expression")
        if not name or not template_id or not cron_expr:
            return {"error": "name, template_id, cron_expression required"}
        job_id = agent.create_scheduled_job(name, template_id, cron_expr)
        return {"job_id": job_id}
    
    elif event == "task.schedule.list":
        return {"jobs": agent.get_scheduled_jobs()}
    
    elif event == "task.stats":
        all_tasks = agent.get_all_tasks(1000)
        stats = {
            "total": len(all_tasks),
            "pending": len([t for t in all_tasks if t.status == "pending"]),
            "scheduled": len([t for t in all_tasks if t.status == "scheduled"]),
            "running": len([t for t in all_tasks if t.status == "running"]),
            "completed": len([t for t in all_tasks if t.status == "completed"]),
            "failed": len([t for t in all_tasks if t.status == "failed"]),
            "cancelled": len([t for t in all_tasks if t.status == "cancelled"]),
            "retrying": len([t for t in all_tasks if t.status == "retrying"])
        }
        return {"stats": stats}
    
    return {"error": f"Unknown event: {event}"}

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        event = sys.argv[1]
        payload = json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}
        result = asyncio.run(handle_event(event, payload))
        print(json.dumps(result))
