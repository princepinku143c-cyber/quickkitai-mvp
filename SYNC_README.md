# QuickKitAI ↔ Twenty CRM Sync Pipeline

A cron-based bi-directional sync pipeline between QuickKitAI's SQLite database and Twenty CRM. Built with Python 3 stdlib only (no external dependencies).

## Architecture

```
┌─────────────────────┐          ┌──────────────────────┐
│   QuickKitAI        │          │   Twenty CRM         │
│   (SQLite)          │◄────────►│   (REST API)         │
│                     │  sync    │                      │
│  leads ─────────────┼──────────►  people + companies  │
│  deals ─────────────┼──────────►  opportunities       │
│  activities ────────┼──────────►  timeline activities │
│  followups ─────────┼──────────►  tasks/reminders     │
│                     │          │                      │
│  agent_logs         │          │                      │
│  sync_mapping       │          │                      │
└─────────────────────┘          └──────────────────────┘
```

## Files

| File | Purpose |
|------|---------|
| `sync_agent_pipeline.py` | Main sync pipeline script |
| `register_cron.py` | Cron job registration manager |
| `config/twenty.yaml` | Twenty CRM connection config (base URL, API key, workspace ID) |
| `config/twenty_migration_map.json` | Field mapping rules between QuickKitAI and Twenty CRM |
| `reports/` | Generated sync reports (JSON) |

## Pipeline Steps

### Step 1: Leads → Twenty CRM
- Reads all leads from QuickKitAI SQLite
- Creates new **people** and **companies** in Twenty CRM for leads not yet synced
- Creates **opportunities** for leads that have deals in QuickKitAI
- Maintains a `sync_mapping` table to track which records have been synced
- Deduplicates by existing mappings (will not re-create synced records)

### Step 2: Twenty CRM → Leads
- Fetches updated people and opportunities from Twenty CRM
- Updates local QuickKitAI lead records with any changes (name, email, phone, LinkedIn URL, job title)
- Updates local deal records from opportunity changes (stage, amount, close date)
- Only updates fields that have actually changed

### Step 3: Followup Tasks
- Checks all open followups in QuickKitAI SQLite
- Finds followups due within the next 24 hours
- Creates task entries in `agent_logs` (as `followup_reminder` actions)
- Logs activities for the associated leads
- Tasks are marked as "pending" for agent processing

### Step 4: Summary Report
- Generates a formatted sync report with counts for all operations
- Saves detailed JSON report to `reports/sync_report_<timestamp>.json`
- Prints report to stdout

## Usage

### Manual Run
```bash
# Full sync pipeline
python3 sync_agent_pipeline.py

# Dry run (shows what would happen, no changes made)
python3 sync_agent_pipeline.py --dry-run

# Quiet mode (outputs JSON report only)
python3 sync_agent_pipeline.py --quiet

# Run a single step
python3 sync_agent_pipeline.py --step=1   # Leads → Twenty only
python3 sync_agent_pipeline.py --step=2   # Twenty → Leads only
python3 sync_agent_pipeline.py --step=3   # Followup check only
```

### Cron Schedule

The pipeline is designed to run every 15 minutes via cron for near-real-time sync.

**Install cron job:**
```bash
python3 register_cron.py --install
```

**Check cron status:**
```bash
python3 register_cron.py
```

**Remove cron job:**
```bash
python3 register_cron.py --remove
```

**Use custom path:**
```bash
python3 register_cron.py --install --path /custom/path/sync_agent_pipeline.py
```

## Database Schema (sync_mapping table)

The pipeline creates and maintains a `sync_mapping` table in QuickKitAI.db:

| Column | Type | Description |
|--------|------|-------------|
| `mapping_id` | INTEGER (PK) | Auto-increment ID |
| `quickkitai_type` | TEXT | Record type in QuickKitAI (`lead`, `deal`) |
| `quickkitai_id` | INTEGER | Record ID in QuickKitAI |
| `twenty_type` | TEXT | Record type in Twenty (`person`, `company`, `opportunity`) |
| `twenty_id` | TEXT | Record ID in Twenty CRM (UUID) |
| `last_synced_at` | TEXT | ISO-8601 timestamp of last sync |
| `sync_status` | TEXT | `active` (default) or `inactive` |

## Field Mapping

### Lead → Person

| QuickKitAI Field | Twenty CRM Field | Transform |
|-----------------|------------------|-----------|
| `name` | `name.firstName`, `name.lastName` | Split on first space |
| `email` | `emails.primaryEmail` | Wrapped in Twenty format |
| `phone` | `phones.primaryPhoneNumber` | Wrapped in Twenty format |
| `linkedin_url` | `linkedinLink.primaryLinkUrl` | Wrapped in link format |
| `niche` | `jobTitle` | Direct mapping |

### Lead → Company

| QuickKitAI Field | Twenty CRM Field | Transform |
|-----------------|------------------|-----------|
| `company` | `name` | Direct mapping |
| (derived) | `domainName` | Auto-generated from company name |

### Deal → Opportunity

| QuickKitAI Field | Twenty CRM Field | Transform |
|-----------------|------------------|-----------|
| `value` | `amount.amountMicros` | Dollars × 1,000,000 |
| `pipeline_stage` | `stage` | Mapped via stage_mapping table |
| `expected_close_date` | `closeDate` | Direct mapping |

### Stage Mapping

| QuickKitAI | Twenty CRM |
|-----------|------------|
| `new` | `NEW` |
| `contacted` | `SCREENING` |
| `qualified` | `SCREENING` |
| `proposal` | `MEETING` |
| `negotiation` | `PROPOSAL` |
| `closed_won` | `WON` |
| `closed_lost` | `LOST` |

## Error Handling

- Network errors are caught and logged per-record (one failed record doesn't stop the pipeline)
- HTTP errors (4xx, 5xx) are reported in the summary
- All errors are accumulated and shown in the final report
- The pipeline exits with code 1 if any step encountered errors
- JSON reports are saved even when errors occur for full traceability

## Configuration

Environment variable overrides (optional):

| Variable | Default | Description |
|----------|---------|-------------|
| `QUICKKITAI_DB` | `./quickkitai.db` | Path to SQLite database |
| `TWENTY_BASE_URL` | From `config/twenty.yaml` | Twenty CRM instance URL |
| `TWENTY_API_KEY` | From `config/twenty.yaml` | API key for authentication |
| `TWENTY_WORKSPACE_ID` | From `config/twenty.yaml` | Workspace ID |

## Requirements

- Python 3.8+
- No external packages (stdlib only: `sqlite3`, `urllib`, `json`, `datetime`, `pathlib`)
- Network access to Twenty CRM instance
- Valid Twenty CRM API key with appropriate permissions
- Write access to QuickKitAI SQLite database

## Verification

```bash
# Run a dry-run to see what would happen
python3 sync_agent_pipeline.py --dry-run

# Run full pipeline
python3 sync_agent_pipeline.py

# Check sync report
cat reports/sync_report_latest.json

# Install cron
python3 register_cron.py --install

# Verify cron is active
python3 register_cron.py
```
