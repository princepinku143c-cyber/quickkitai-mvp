#!/usr/bin/env python3
"""
Analytics Agent - Core analytics engine for QuickKitAI
Tracks: tasks, conversions, agent performance, system metrics
"""
import asyncio
import json
import os
import time
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
import sqlite3
import httpx

DB_PATH = "/opt/data/quickkitai_mvp/analytics.db"

@dataclass
class TaskMetric:
    timestamp: str
    agent: str
    event_type: str
    status: str
    duration_ms: float
    priority: int

@dataclass
class ConversionMetric:
    timestamp: str
    stage: str
    count: int
    conversion_rate: float

@dataclass
class AgentPerformance:
    agent: str
    total_tasks: int
    completed: int
    failed: int
    avg_duration_ms: float
    success_rate: float
    last_active: str

class AnalyticsAgent:
    def __init__(self):
        self.init_db()
        self.agent_manager_url = "http://127.0.0.1:8087"
    
    def init_db(self):
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("""
            CREATE TABLE IF NOT EXISTS task_metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT,
                agent TEXT,
                event_type TEXT,
                status TEXT,
                duration_ms REAL,
                priority INTEGER
            )
        """)
        c.execute("""
            CREATE TABLE IF NOT EXISTS conversion_metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT,
                stage TEXT,
                count INTEGER,
                conversion_rate REAL
            )
        """)
        c.execute("""
            CREATE TABLE IF NOT EXISTS agent_performance (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT,
                agent TEXT,
                total_tasks INTEGER,
                completed INTEGER,
                failed INTEGER,
                avg_duration_ms REAL,
                success_rate REAL,
                last_active TEXT
            )
        """)
        c.execute("""
            CREATE TABLE IF NOT EXISTS system_metrics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT,
                cpu_percent REAL,
                memory_percent REAL,
                disk_percent REAL,
                active_agents INTEGER,
                total_tasks INTEGER
            )
        """)
        conn.commit()
        conn.close()
    
    def record_task(self, metric: TaskMetric):
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("""
            INSERT INTO task_metrics (timestamp, agent, event_type, status, duration_ms, priority)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (metric.timestamp, metric.agent, metric.event_type, metric.status, metric.duration_ms, metric.priority))
        conn.commit()
        conn.close()
    
    def record_conversion(self, metric: ConversionMetric):
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("""
            INSERT INTO conversion_metrics (timestamp, stage, count, conversion_rate)
            VALUES (?, ?, ?, ?)
        """, (metric.timestamp, metric.stage, metric.count, metric.conversion_rate))
        conn.commit()
        conn.close()
    
    def record_agent_performance(self, perf: AgentPerformance):
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("""
            INSERT INTO agent_performance (timestamp, agent, total_tasks, completed, failed, avg_duration_ms, success_rate, last_active)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        """, (perf.timestamp, perf.agent, perf.total_tasks, perf.completed, perf.failed, perf.avg_duration_ms, perf.success_rate, perf.last_active))
        conn.commit()
        conn.close()
    
    def record_system_metrics(self, cpu: float, mem: float, disk: float, active_agents: int, total_tasks: int):
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("""
            INSERT INTO system_metrics (timestamp, cpu_percent, memory_percent, disk_percent, active_agents, total_tasks)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (datetime.now().isoformat(), cpu, mem, disk, active_agents, total_tasks))
        conn.commit()
        conn.close()
    
    def get_task_timeline(self, hours: int = 24) -> List[Dict]:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        since = (datetime.now() - timedelta(hours=hours)).isoformat()
        c.execute("""
            SELECT timestamp, agent, event_type, status, duration_ms, priority
            FROM task_metrics WHERE timestamp > ? ORDER BY timestamp
        """, (since,))
        rows = c.fetchall()
        conn.close()
        return [{"timestamp": r[0], "agent": r[1], "event_type": r[2], "status": r[3], "duration_ms": r[4], "priority": r[5]} for r in rows]
    
    def get_conversion_funnel(self) -> List[Dict]:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute("""
            SELECT stage, MAX(count) as count, MAX(conversion_rate) as rate
            FROM conversion_metrics 
            WHERE timestamp > ? 
            GROUP BY stage ORDER BY 
            CASE stage 
                WHEN 'leads' THEN 1 
                WHEN 'qualified' THEN 2 
                WHEN 'proposals' THEN 3 
                WHEN 'negotiation' THEN 4 
                WHEN 'closed' THEN 5 
            END
        """, ((datetime.now() - timedelta(days=7)).isoformat(),))
        rows = c.fetchall()
        conn.close()
        return [{"stage": r[0], "count": r[1], "conversion_rate": r[2]} for r in rows]
    
    def get_agent_performance(self, hours: int = 24) -> List[Dict]:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        since = (datetime.now() - timedelta(hours=hours)).isoformat()
        c.execute("""
            SELECT agent, 
                   MAX(total_tasks) as total_tasks,
                   MAX(completed) as completed,
                   MAX(failed) as failed,
                   MAX(avg_duration_ms) as avg_duration_ms,
                   MAX(success_rate) as success_rate,
                   MAX(last_active) as last_active
            FROM agent_performance WHERE timestamp > ? GROUP BY agent
        """, (since,))
        rows = c.fetchall()
        conn.close()
        return [{"agent": r[0], "total_tasks": r[1], "completed": r[2], "failed": r[3], "avg_duration_ms": r[4], "success_rate": r[5], "last_active": r[6]} for r in rows]
    
    def get_system_metrics(self, hours: int = 24) -> List[Dict]:
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        since = (datetime.now() - timedelta(hours=hours)).isoformat()
        c.execute("""
            SELECT timestamp, cpu_percent, memory_percent, disk_percent, active_agents, total_tasks
            FROM system_metrics WHERE timestamp > ? ORDER BY timestamp
        """, (since,))
        rows = c.fetchall()
        conn.close()
        return [{"timestamp": r[0], "cpu": r[1], "memory": r[2], "disk": r[3], "active_agents": r[4], "total_tasks": r[5]} for r in rows]
    
    async def collect_from_agent_manager(self):
        """Pull live data from Agent Manager and store"""
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                health = await client.get(f"{self.agent_manager_url}/health")
                agents = await client.get(f"{self.agent_manager_url}/agents")
                queue = await client.get(f"{self.agent_manager_url}/queue")
                
                health_data = health.json()
                agents_data = agents.json()
                queue_data = queue.json()
                
                # Record system metrics
                import psutil
                cpu = psutil.cpu_percent()
                mem = psutil.virtual_memory().percent
                disk = psutil.disk_usage('/').percent
                self.record_system_metrics(cpu, mem, disk, health_data.get("agents_running", 0), health_data.get("tasks_queued", 0))
                
                # Record agent performance
                for agent_name, info in agents_data.get("agents", {}).items():
                    perf = AgentPerformance(
                        timestamp=datetime.now().isoformat(),
                        agent=agent_name,
                        total_tasks=info.get("total_tasks", 0),
                        completed=info.get("completed", 0),
                        failed=info.get("failed", 0),
                        avg_duration_ms=info.get("avg_duration_ms", 0),
                        success_rate=info.get("success_rate", 0),
                        last_active=info.get("last_active", datetime.now().isoformat())
                    )
                    self.record_agent_performance(perf)
                
                # Record task metrics from queue
                for task in queue_data.get("tasks", []):
                    if task.get("started_at") and task.get("completed_at"):
                        start = datetime.fromisoformat(task["started_at"])
                        end = datetime.fromisoformat(task["completed_at"])
                        duration = (end - start).total_seconds() * 1000
                    else:
                        duration = 0
                    
                    metric = TaskMetric(
                        timestamp=task.get("created_at", datetime.now().isoformat()),
                        agent=task.get("agent", "unknown"),
                        event_type=task.get("event_type", "unknown"),
                        status=task.get("status", "unknown"),
                        duration_ms=duration,
                        priority=task.get("priority", 2)
                    )
                    self.record_task(metric)
                
                # Calculate conversion funnel from CRM data (mock for now)
                stages = ["leads", "qualified", "proposals", "negotiation", "closed"]
                counts = [100, 60, 40, 25, 15]
                for i, (stage, count) in enumerate(zip(stages, counts)):
                    rate = (count / counts[0] * 100) if counts[0] > 0 else 0
                    self.record_conversion(ConversionMetric(
                        timestamp=datetime.now().isoformat(),
                        stage=stage,
                        count=count,
                        conversion_rate=rate
                    ))
                
                return {"status": "collected", "timestamp": datetime.now().isoformat()}
        except Exception as e:
            return {"status": "error", "error": str(e)}

# ============================================================
# AGENT ENTRY POINT
# ============================================================
async def handle_event(event: str, payload: dict) -> dict:
    analytics = AnalyticsAgent()
    
    if event == "analytics.collect":
        return await analytics.collect_from_agent_manager()
    
    elif event == "analytics.task_completed":
        metric = TaskMetric(
            timestamp=datetime.now().isoformat(),
            agent=payload.get("agent", "unknown"),
            event_type=payload.get("event_type", "unknown"),
            status="completed",
            duration_ms=payload.get("duration_ms", 0),
            priority=payload.get("priority", 2)
        )
        analytics.record_task(metric)
        return {"status": "recorded"}
    
    elif event == "analytics.task_failed":
        metric = TaskMetric(
            timestamp=datetime.now().isoformat(),
            agent=payload.get("agent", "unknown"),
            event_type=payload.get("event_type", "unknown"),
            status="failed",
            duration_ms=payload.get("duration_ms", 0),
            priority=payload.get("priority", 2)
        )
        analytics.record_task(metric)
        return {"status": "recorded"}
    
    elif event == "analytics.get_timeline":
        hours = payload.get("hours", 24)
        return {"data": analytics.get_task_timeline(hours)}
    
    elif event == "analytics.get_funnel":
        return {"data": analytics.get_conversion_funnel()}
    
    elif event == "analytics.get_agent_performance":
        hours = payload.get("hours", 24)
        return {"data": analytics.get_agent_performance(hours)}
    
    elif event == "analytics.get_system_metrics":
        hours = payload.get("hours", 24)
        return {"data": analytics.get_system_metrics(hours)}
    
    return {"error": f"Unknown event: {event}"}

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        event = sys.argv[1]
        payload = json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}
        result = asyncio.run(handle_event(event, payload))
        print(json.dumps(result))
