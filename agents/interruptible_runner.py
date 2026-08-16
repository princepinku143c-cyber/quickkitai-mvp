#!/usr/bin/env python3
"""
Interruptible Task Runner for QuickKitAI
- Runs tasks with interruption support
- On interruption: redistributes remaining work to available agents
- Uses Event Bus for agent communication
"""
from __future__ import annotations
import asyncio
import json
import signal
import sys
import time
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable, Optional
import threading

# Add project root to path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from agents.agent_registry import agent_registry
from agents.event_bus import EventBus, event_bus
from agents.task_queue import TaskQueue, task_queue

@dataclass
class Task:
    id: str
    event_type: str
    payload: dict
    priority: int = 5
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    assigned_agent: Optional[str] = None
    status: str = "pending"  # pending, running, completed, failed, interrupted
    result: Any = None
    interruption_token: Optional[threading.Event] = None

class InterruptibleRunner:
    """Task runner that supports graceful interruption and redistribution."""
    
    def __init__(self):
        self.running_tasks: dict[str, Task] = {}
        self.interruption_event = threading.Event()
        self._lock = threading.Lock()
        self._shutdown = False
        
    def register_interruption_handler(self):
        """Register signal handlers for graceful interruption."""
        signal.signal(signal.SIGINT, self._handle_interrupt)
        signal.signal(signal.SIGTERM, self._handle_interrupt)
        
    def _handle_interrupt(self, signum, frame):
        """Handle interruption signal - redistribute tasks."""
        print(f"\n⚡ INTERRUPTION RECEIVED (signal {signum})")
        print("🔄 Redistributing running tasks to available agents...")
        self.interruption_event.set()
        self._redistribute_tasks()
        
    def _redistribute_tasks(self):
        """Redistribute interrupted tasks to available agents."""
        with self._lock:
            interrupted = [
                t for t in self.running_tasks.values() 
                if t.status == "running" and t.assigned_agent
            ]
            
        for task in interrupted:
            print(f"   📤 Redistributing task {task.id} from {task.assigned_agent}")
            # Find available agent for this event type
            available = agent_registry.find_agents_for_event(task.event_type)
            # Filter out the original agent
            available = [a for a in available if a["name"] != task.assigned_agent]
            
            if available:
                new_agent = available[0]["name"]
                print(f"   ✅ Reassigned to {new_agent}")
                # Re-queue with new agent
                task_queue.enqueue(
                    event_type=task.event_type,
                    payload=task.payload,
                    priority=task.priority,
                    preferred_agent=new_agent
                )
            else:
                print(f"   ⚠️ No available agent for {task.event_type}, re-queueing")
                task_queue.enqueue(
                    event_type=task.event_type,
                    payload=task.payload,
                    priority=task.priority
                )
            
            # Mark original as interrupted
            with self._lock:
                task.status = "interrupted"
                task.assigned_agent = None
                
    def run_task(self, task: Task, agent_handler: Callable) -> Any:
        """Run a task with interruption checking."""
        task.status = "running"
        task.interruption_token = threading.Event()
        
        with self._lock:
            self.running_tasks[task.id] = task
            
        try:
            # Run with periodic interruption checks
            result = self._run_with_interrupt_checks(task, agent_handler)
            task.status = "completed"
            task.result = result
            return result
            
        except Exception as e:
            task.status = "failed"
            task.result = {"error": str(e)}
            raise
            
        finally:
            with self._lock:
                self.running_tasks.pop(task.id, None)
                
    def _run_with_interrupt_checks(self, task: Task, handler: Callable) -> Any:
        """Run handler with periodic interruption checks."""
        # For async handlers
        if asyncio.iscoroutinefunction(handler):
            return asyncio.run(self._async_run_with_checks(task, handler))
        else:
            return self._sync_run_with_checks(task, handler)
            
    def _sync_run_with_checks(self, task: Task, handler: Callable) -> Any:
        """Run sync handler with interruption checks."""
        # Simple approach: run handler, check interruption before/after
        if self.interruption_event.is_set():
            raise InterruptedError("Task interrupted by user")
            
        result = handler(task.payload)
        
        if self.interruption_event.is_set():
            raise InterruptedError("Task interrupted by user")
            
        return result
        
    async def _async_run_with_checks(self, task: Task, handler: Callable) -> Any:
        """Run async handler with interruption checks."""
        if self.interruption_event.is_set():
            raise InterruptedError("Task interrupted by user")
            
        result = await handler(task.payload)
        
        if self.interruption_event.is_set():
            raise InterruptedError("Task interrupted by user")
            
        return result
        
    def submit_task(self, event_type: str, payload: dict, priority: int = 5, 
                    preferred_agent: Optional[str] = None) -> str:
        """Submit a task to the queue."""
        task_id = f"task_{int(time.time() * 1000)}"
        task_queue.enqueue(
            event_type=event_type,
            payload=payload,
            priority=priority,
            preferred_agent=preferred_agent
        )
        return task_id
        
    def process_queue(self, agent_handlers: dict[str, Callable]):
        """Process queued tasks, assigning to available agents."""
        while not self._shutdown:
            # Check for interruption
            if self.interruption_event.is_set():
                print("🔄 Processing interrupted, redistributing...")
                self._redistribute_tasks()
                self.interruption_event.clear()
                
            # Get next task
            task_data = task_queue.dequeue()
            if not task_data:
                time.sleep(0.5)
                continue
                
            event_type = task_data.get("event_type")
            payload = task_data.get("payload", {})
            priority = task_data.get("priority", 5)
            preferred = task_data.get("preferred_agent")
            
            # Find best agent
            agents = agent_registry.find_agents_for_event(event_type)
            if preferred:
                agents = [a for a in agents if a["name"] == preferred] + \
                         [a for a in agents if a["name"] != preferred]
                         
            if not agents:
                print(f"⚠️ No agent for {event_type}, re-queueing")
                task_queue.enqueue(event_type=event_type, payload=payload, priority=priority)
                time.sleep(1)
                continue
                
            agent_info = agents[0]
            agent_name = agent_info["name"]
            handler = agent_handlers.get(agent_name)
            
            if not handler:
                print(f"⚠️ No handler for {agent_name}, skipping")
                continue
                
            # Run task
            task = Task(
                id=f"task_{int(time.time() * 1000)}",
                event_type=event_type,
                payload=payload,
                priority=priority,
                assigned_agent=agent_name
            )
            
            print(f"▶️ Task {task.id} → {agent_name} ({event_type})")
            try:
                self.run_task(task, handler)
                print(f"✅ Task {task.id} completed")
            except InterruptedError:
                print(f"⏸️ Task {task.id} interrupted")
            except Exception as e:
                print(f"❌ Task {task.id} failed: {e}")
                
    def shutdown(self):
        """Graceful shutdown."""
        self._shutdown = True
        self.interruption_event.set()
        self._redistribute_tasks()


# Singleton
interruptible_runner = InterruptibleRunner()
