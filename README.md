# QuickKitAI MVP

This is the simple one-file backend for the first working version of QuickKitAI.

## Run
```bash
python3 quickkitai_server.py
```

By default it binds to `0.0.0.0:8080` so it can be opened from another device on the same network if the network allows it.

## Open in browser
- On the same machine: `http://127.0.0.1:8080/`
- From another device on the same network: `http://<your-computer-LAN-IP>:8080/`

## API
- `GET /api/health`
- `GET /api/leads`
- `POST /api/leads`
- `GET /api/leads/:id`
- `PATCH /api/leads/:id`
- `POST /api/leads/:id/activities`
- `POST /api/deals`
- `POST /api/followups`
- `GET /api/dashboard/overview`
- `GET /api/dashboard/pipeline`
- `GET /api/dashboard/followups`
- `GET /api/agents`
- `POST /api/seed-demo`

## Files
- `quickkitai_server.py` — server + dashboard + SQLite
- `prompts/` — agent prompt files
- `quickkitai.db` — auto-created database

## Notes
- No third-party install needed.
- Dedupe works by email, phone, or LinkedIn URL.
- All agents share the same database.
