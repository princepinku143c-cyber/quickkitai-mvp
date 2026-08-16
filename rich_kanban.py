#!/usr/bin/env python3
"""
RICH KANBAN BOARD (Production-Grade)
- Agents pull tasks from board
- Crash → resume from checkpoint
- Human review gate
- Visual status (todo/in_progress/done/review)
"""
import json, os, datetime

BOARD = "/opt/data/quickkitai_mvp/kanban_board.json"

def load_board():
    if os.path.exists(BOARD):
        with open(BOARD) as f:
            return json.load(f)
    return {"tasks": {}, "history": []}

def save_board(board):
    with open(BOARD, 'w') as f:
        json.dump(board, f, indent=2)

def add_task(task_id, title, agent, status="todo"):
    board = load_board()
    board["tasks"][task_id] = {
        "title": title,
        "agent": agent,
        "status": status,
        "created": datetime.datetime.now().isoformat(),
        "checkpoint": None,
        "review_needed": False
    }
    save_board(board)
    print(f"➕ Task {task_id}: {title} → {agent}")

def update_status(task_id, status, checkpoint=None, review_needed=False):
    board = load_board()
    if task_id in board["tasks"]:
        board["tasks"][task_id]["status"] = status
        if checkpoint:
            board["tasks"][task_id]["checkpoint"] = checkpoint
        board["tasks"][task_id]["review_needed"] = review_needed
        board["history"].append({
            "task": task_id, "status": status, 
            "time": datetime.datetime.now().isoformat()
        })
        save_board(board)
        print(f"🔄 {task_id} → {status}")

def resume_crashed():
    """Find crashed tasks and resume from checkpoint."""
    board = load_board()
    resumed = 0
    for tid, t in board["tasks"].items():
        if t["status"] == "crashed":
            t["status"] = "in_progress"
            t["checkpoint"] = t.get("checkpoint") or "restart"
            resumed += 1
    if resumed:
        save_board(board)
        print(f"♻️ Resumed {resumed} crashed tasks")
    return resumed

def human_review():
    """List tasks needing review."""
    board = load_board()
    pending = [tid for tid, t in board["tasks"].items() if t.get("review_needed")]
    if pending:
        print(f"👤 Human Review Needed: {pending}")
    return pending

def render():
    """Visual board."""
    board = load_board()
    print("\n📋 KANBAN BOARD")
    print("="*50)
    cols = {"todo": [], "in_progress": [], "review": [], "done": []}
    for tid, t in board["tasks"].items():
        cols.get(t["status"], cols["todo"]).append(tid)
    for col, tasks in cols.items():
        print(f"\n[{col.upper()}] ({len(tasks)})")
        for tid in tasks:
            t = board["tasks"][tid]
            print(f"  {tid}: {t['title']} ({t['agent']})")
    print("="*50)

if __name__ == "__main__":
    import sys
    if len(sys.argv) < 2:
        render()
    elif sys.argv[1] == "add":
        add_task(sys.argv[2], sys.argv[3], sys.argv[4])
    elif sys.argv[1] == "update":
        update_status(sys.argv[2], sys.argv[3])
    elif sys.argv[1] == "resume":
        resume_crashed()
    elif sys.argv[1] == "review":
        human_review()
    elif sys.argv[1] == "render":
        render()
