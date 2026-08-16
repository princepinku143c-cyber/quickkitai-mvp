# Upgraded Skills (Supplements - added 2026-08-07, §40)

## browser-use
- Type: AI browser agent (LLM-driven)
- Install: `uv pip install browser-use` (features venv)
- Use: `from browser_use import Agent` — autonomous web tasks, 89% WebVoyager
- Reuses VPS Chromium (no extra disk)
- Best for: laptop/VNC control upgrade

## aider
- Type: Terminal git-native coding
- Install: `uv tool install --python 3.12 aider-chat`
- Path: /opt/data/profiles/swarm/home/.local/bin/aider
- Use: `aider --model <x>` in codebase
- Best for: quick terminal coding (supplement to openhands)

## mermaid
- Type: Diagram from code (md)
- Install: `npm i -g @mermaid-js/mermaid-cli` (PUPPETEER_SKIP_DOWNLOAD=1)
- Path: /opt/data/profiles/swarm/home/.npm-global/bin/mmdc
- Use: `mmdc -i in.md -o out.svg`
- Best for: architecture diagrams (supplement to excalidraw)

## paperqa
- Type: Q&A on paper corpus
- Install: `uv pip install paper-qa` (features venv)
- Use: `from paperqa import ask`
- Best for: deep research (supplement to arxiv)

## Permanent skills (unchanged): plan, github-pr, excalidraw, arxiv, honcho, openhands, blackbox, grok, antigravity
