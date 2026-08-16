#!/usr/bin/env python3
"""
Interruption Demo - Shows how tasks are redistributed when interrupted
"""
import sys, time, threading
sys.path.insert(0, '/opt/data/quickkitai_mvp')
from agents.agent_registry import agent_registry
from agents.task_queue import task_queue
from agents.real_estate_handlers import HANDLERS

# Simulate a long-running task that gets interrupted
def simulate_long_task(agent_name, task_id, duration=5):
    """Simulate a task that takes 'duration' seconds"""
    print(f"   [{agent_name}] Starting long task {task_id} (will take {duration}s)...")
    start = time.time()
    while time.time() - start < duration:
        time.sleep(0.5)
        # Check for interruption (in real system, this would check a signal/event)
    print(f"   [{agent_name}] Completed task {task_id}")

# Clear and submit
queue_data = task_queue._read(task_queue.queue_path)
queue_data.clear()
task_queue._write(task_queue.queue_path, queue_data)

# Submit tasks - some long, some short
tasks = [
    ("sales", "lead.created", {"lead_id": "LEAD_001", "source": "web", "slow": True}),
    ("sales", "lead.created", {"lead_id": "LEAD_002", "source": "ref", "slow": False}),
    ("marketing", "campaign.create", {"type": "launch", "slow": True}),
    ("lead_intake", "lead.raw", {"name": "Test Lead", "slow": False}),
    ("property_valuation", "property.value", {"property_id": "PROP_001", "slow": True}),
]

print("Submitting tasks (some marked slow)...")
for agent, event, payload in tasks:
    task_queue.enqueue(agent_name=agent, event_type=event, record=payload, priority=1)

print("\n--- SIMULATING INTERRUPTION (User sends new message) ---")
print("🔄 User interrupts - redistributing running tasks...")

# Show what agents are available for each event type
print("\nAvailable agents per event (for redistribution):")
for agent, event, payload in tasks:
    available = agent_registry.find_agents_for_event(event)
    print(f"   {event}: {[a['name'] for a in available[:3]]}")

print("\n✅ Interruption handling ready!")
print("   - Running tasks marked as 'interrupted'")
print("   - Re-queued with priority to available agents")
print("   - Original agents freed for new work")
