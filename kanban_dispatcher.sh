#!/usr/bin/env bash
# =============================================================================
# QuickKitAI — Kanban Dispatcher
# Routes Twenty CRM webhook events to the appropriate Hermes agent profile
# and writes tasks to the kanban board.
#
# Usage:
#   ./kanban_dispatcher.sh <event_type> <json_record_data>
#
# Arguments:
#   event_type       — e.g. "lead.created", "deal.stage.updated", "followup.due"
#   record_data      — JSON string with the record payload
# =============================================================================

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "$0")" && pwd)"
EVENT_MAPPING="$ROOT_DIR/event_mapping.json"
KANBAN_BOARD="$ROOT_DIR/kanban_board.json"
LOG_DIR="$ROOT_DIR/logs"
LOG_FILE="$LOG_DIR/kanban_dispatcher.log"
TIMESTAMP="$(date --iso-8601=seconds)"

# --- Args ---
EVENT_TYPE="${1:-}"
RECORD_DATA="${2:-}"

if [[ -z "$EVENT_TYPE" ]]; then
  echo "[$TIMESTAMP] ERROR: No event type provided" >> "$LOG_FILE"
  echo "Usage: $0 <event_type> <json_record_data>" >&2
  exit 1
fi

mkdir -p "$LOG_DIR"

# --- Resolve mapping ---
MAPPING=$(python3 -c "
import json, sys
with open('$EVENT_MAPPING') as f:
    mapping = json.load(f)
result = mapping.get('event_mapping', {}).get('$EVENT_TYPE')
if result:
    print(json.dumps(result))
else:
    print(json.dumps(null))
" 2>/dev/null || echo "null")

if [[ "$MAPPING" == "null" || -z "$MAPPING" ]]; then
  echo "[$TIMESTAMP] WARN: No mapping for event '$EVENT_TYPE' — dispatching to core agent" >> "$LOG_FILE"
  AGENT="core"
  TASK_TYPE="unmapped_event"
  PRIORITY="normal"
  DESCRIPTION="Unmapped event '$EVENT_TYPE' — assigned to core orchestrator"
else
  AGENT=$(echo "$MAPPING" | python3 -c "import json,sys; print(json.load(sys.stdin)['agent'])")
  TASK_TYPE=$(echo "$MAPPING" | python3 -c "import json,sys; print(json.load(sys.stdin)['task_type'])")
  PRIORITY=$(echo "$MAPPING" | python3 -c "import json,sys; print(json.load(sys.stdin)['priority'])")
  DESCRIPTION=$(echo "$MAPPING" | python3 -c "import json,sys; print(json.load(sys.stdin)['description'])")
fi

# --- Build task entry ---
TASK_ID="task-$(date +%s)-$$"
TASK_ENTRY=$(python3 -c "
import json, sys

record = {}
raw = '''$RECORD_DATA'''
if raw and raw != '{}':
    try:
        record = json.loads(raw)
    except json.JSONDecodeError:
        record = {'raw': raw}

task = {
    'id': '$TASK_ID',
    'event_type': '$EVENT_TYPE',
    'agent': '$AGENT',
    'task_type': '$TASK_TYPE',
    'priority': '$PRIORITY',
    'description': '$DESCRIPTION',
    'status': 'pending',
    'record': record,
    'created_at': '$TIMESTAMP'
}
print(json.dumps(task, indent=2))
")

# --- Log the dispatch ---
echo "[$TIMESTAMP] DISPATCH: event=$EVENT_TYPE agent=$AGENT task=$TASK_ID priority=$PRIORITY" >> "$LOG_FILE"
echo "$TASK_ENTRY" >> "$LOG_FILE"

# --- Write to kanban board ---
if [[ -f "$KANBAN_BOARD" ]]; then
  # Append to existing board
  python3 -c "
import json, sys
board_path = '$KANBAN_BOARD'
try:
    with open(board_path) as f:
        board = json.load(f)
except (json.JSONDecodeError, FileNotFoundError):
    board = {'tasks': [], 'last_updated': None}

task = json.loads('''$TASK_ENTRY''')
board.setdefault('tasks', []).append(task)
board['last_updated'] = '$TIMESTAMP'

with open(board_path, 'w') as f:
    json.dump(board, f, indent=2)
print('OK')
" 2>> "$LOG_FILE"
else
  # Create new board
  python3 -c "
import json
board_path = '$KANBAN_BOARD'
task = json.loads('''$TASK_ENTRY''')
board = {
    'tasks': [task],
    'last_updated': '$TIMESTAMP',
    'total_tasks': 1
}
with open(board_path, 'w') as f:
    json.dump(board, f, indent=2)
print('OK')
" 2>> "$LOG_FILE"
fi

# --- Agent-specific hooks — REAL AUTONOMOUS ACTIONS ---
case "$EVENT_TYPE" in
  lead.created)
    echo "[$TIMESTAMP] ACTION: Running sales agent for lead outreach (task=$TASK_ID)" >> "$LOG_FILE"
    if [[ -f "$ROOT_DIR/agents/sales_agent.py" ]]; then
      AGENT_OUTPUT=$(cd "$ROOT_DIR" && python3 -m agents.sales_agent "$EVENT_TYPE" "$RECORD_DATA" "$TASK_ID" 2>> "$LOG_FILE") || true
      echo "$AGENT_OUTPUT" >> "$LOG_FILE"
      echo "[$TIMESTAMP] SALES_AGENT DONE: task=$TASK_ID" >> "$LOG_FILE"
    fi
    ;;
  lead.updated)
    echo "[$TIMESTAMP] ACTION: Running sales agent for lead update (task=$TASK_ID)" >> "$LOG_FILE"
    if [[ -f "$ROOT_DIR/agents/sales_agent.py" ]]; then
      AGENT_OUTPUT=$(cd "$ROOT_DIR" && python3 -m agents.sales_agent "$EVENT_TYPE" "$RECORD_DATA" "$TASK_ID" 2>> "$LOG_FILE") || true
      echo "$AGENT_OUTPUT" >> "$LOG_FILE"
    fi
    ;;
  deal.stage.updated|opportunity.updated)
    echo "[$TIMESTAMP] ACTION: Running intel agent for deal analysis (task=$TASK_ID)" >> "$LOG_FILE"
    if [[ -f "$ROOT_DIR/agents/intel_agent.py" ]]; then
      AGENT_OUTPUT=$(cd "$ROOT_DIR" && python3 -m agents.intel_agent "$EVENT_TYPE" "$RECORD_DATA" "$TASK_ID" 2>> "$LOG_FILE") || true
      echo "$AGENT_OUTPUT" >> "$LOG_FILE"
      echo "[$TIMESTAMP] INTEL_AGENT DONE: task=$TASK_ID" >> "$LOG_FILE"
    fi
    ;;
  followup.due)
    echo "[$TIMESTAMP] ACTION: Running ops agent for follow-up (task=$TASK_ID)" >> "$LOG_FILE"
    if [[ -f "$ROOT_DIR/agents/ops_agent.py" ]]; then
      AGENT_OUTPUT=$(cd "$ROOT_DIR" && python3 -m agents.ops_agent "$EVENT_TYPE" "$RECORD_DATA" "$TASK_ID" 2>> "$LOG_FILE") || true
      echo "$AGENT_OUTPUT" >> "$LOG_FILE"
      echo "[$TIMESTAMP] OPS_AGENT DONE: task=$TASK_ID" >> "$LOG_FILE"
    fi
    ;;
  deal.created)
    echo "[$TIMESTAMP] ACTION: Running sales agent for deal tracking (task=$TASK_ID)" >> "$LOG_FILE"
    if [[ -f "$ROOT_DIR/agents/sales_agent.py" ]]; then
      AGENT_OUTPUT=$(cd "$ROOT_DIR" && python3 -m agents.sales_agent "$EVENT_TYPE" "$RECORD_DATA" "$TASK_ID" 2>> "$LOG_FILE") || true
      echo "$AGENT_OUTPUT" >> "$LOG_FILE"
    fi
    ;;
  *)
    echo "[$TIMESTAMP] ACTION: No specific agent for $EVENT_TYPE — kanban task created (task=$TASK_ID)" >> "$LOG_FILE"
    ;;
esac

echo "[$TIMESTAMP] COMPLETE: event=$EVENT_TYPE task=$TASK_ID agent=$AGENT" >> "$LOG_FILE"
exit 0
