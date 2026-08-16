#!/usr/bin/env python3
"""
QuickKitAI — Rank Dashboard (Port 8089)
==========================================
Lightweight HTTP dashboard showing real-time rankings across Google and LLMs.

Shows:
- Current rankings for all keywords across Google/Bing/LLMs
- Position changes (up/down arrows)
- LLM presence scores
- Auto-refresh every 60 seconds
- Links to main Ops Dashboard at :8086

Port: 8089
"""

from __future__ import annotations

import json
import logging
import os
import sys
import urllib.request
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

sys.path.insert(0, str(Path(__file__).resolve().parent))

try:
    from flask import Flask, render_template_string, jsonify
except ImportError:
    import subprocess
    subprocess.check_call([sys.executable, "-m", "pip", "install", "flask", "-q"])
    from flask import Flask, render_template_string, jsonify

from agents.ranking_data import TARGET_KEYWORDS, SOURCES, get_store

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger("rank_dashboard")

OPS_DASHBOARD_URL = os.environ.get("OPS_DASHBOARD_URL", "http://200.97.174.111:8086")

app = Flask(__name__)

# ---------------------------------------------------------------------------
# API: Fetch rankings from data store
# ---------------------------------------------------------------------------
@app.route("/api/rankings")
def api_rankings():
    """Return all current rankings."""
    store = get_store()
    try:
        summary = store.get_summary()
        trends = {}
        for kw in TARGET_KEYWORDS:
            kw_trends = {}
            for src in SOURCES:
                history = store.get_history(kw, src, limit=10)
                if history:
                    ranks = [h.get("rank") for h in history if h.get("rank") is not None]
                    kw_trends[src] = {
                        "current": ranks[-1] if ranks else None,
                        "best": min(ranks) if ranks else None,
                        "worst": max(ranks) if ranks else None,
                        "checks": len(history),
                        "history": history[-5:],
                    }
                else:
                    kw_trends[src] = {"current": None, "best": None, "worst": None, "checks": 0, "history": []}
            trends[kw] = kw_trends
    except Exception as e:
        logger.warning("Failed to load rankings: %s", e)
        summary = {}
        trends = {}

    # Compute stats
    total_checks = 0
    found_count = 0
    for kw, sources in summary.items():
        for src, rec in sources.items():
            total_checks += 1
            if rec.get("found"):
                found_count += 1

    return jsonify({
        "rankings": summary,
        "trends": trends,
        "target_keywords": TARGET_KEYWORDS,
        "sources": SOURCES,
        "stats": {
            "total_checks": total_checks,
            "found": found_count,
            "not_found": total_checks - found_count,
        },
        "timestamp": datetime.now(timezone.utc).isoformat(),
    })


# ---------------------------------------------------------------------------
# Dashboard HTML
# ---------------------------------------------------------------------------
DASHBOARD_HTML = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>QuickKitAI Rank Dashboard</title>
    <style>
        * { margin: 0; padding: 0; box-sizing: border-box; }
        body {
            font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, sans-serif;
            background: #0d1117;
            color: #c9d1d9;
            padding: 20px;
        }
        .header {
            display: flex; justify-content: space-between; align-items: center;
            margin-bottom: 24px; padding-bottom: 16px;
            border-bottom: 1px solid #30363d;
            flex-wrap: wrap; gap: 10px;
        }
        .header h1 { font-size: 24px; color: #58a6ff; }
        .header .ts { color: #8b949e; font-size: 13px; }
        .header .status-badge {
            padding: 4px 12px; border-radius: 12px;
            font-size: 13px; display: inline-block;
        }
        .badge-ok { background: #238636; color: #fff; }
        .badge-warn { background: #d29922; color: #000; }
        .link-row {
            display: flex; gap: 10px; margin: 16px 0; flex-wrap: wrap;
        }
        .link-btn {
            padding: 8px 16px; border-radius: 6px; border: 1px solid #30363d;
            background: #1f2a3f; color: #58a6ff; text-decoration: none;
            font-size: 13px; transition: all 0.2s;
        }
        .link-btn:hover { background: #1f3460; }
        .card {
            background: #161b22; border: 1px solid #30363d; border-radius: 8px;
            padding: 16px; margin-bottom: 16px;
        }
        .card h2 { font-size: 16px; margin-bottom: 12px; color: #58a6ff; }
        table { width: 100%; border-collapse: collapse; font-size: 13px; }
        th { text-align: left; padding: 8px 6px; border-bottom: 1px solid #30363d; color: #8b949e; text-transform: uppercase; font-size: 11px; }
        td { padding: 8px 6px; border-bottom: 1px solid #21262d; }
        .keyword-cell { font-weight: 500; color: #f0f6fc; }
        .rank-cell { text-align: center; font-weight: 600; }
        .rank-found { color: #3fb950; }
        .rank-not-found { color: #484f58; }
        .rank-pending { color: #d29922; }
        .score-bar {
            display: inline-block; height: 6px; border-radius: 3px;
            background: #21262d; width: 60px; vertical-align: middle; margin-right: 6px;
        }
        .score-fill { height: 6px; border-radius: 3px; }
        .score-high { background: #3fb950; }
        .score-mid { background: #d29922; }
        .score-low { background: #da3633; }
        .source-icon { font-size: 14px; }
        .trend-up { color: #3fb950; }
        .trend-down { color: #da3633; }
        .trend-flat { color: #8b949e; }
        .stats-grid {
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
            gap: 12px; margin-bottom: 16px;
        }
        .stat-card {
            background: #161b22; border: 1px solid #30363d; border-radius: 8px;
            padding: 14px; text-align: center;
        }
        .stat-card .value { font-size: 24px; font-weight: bold; color: #58a6ff; }
        .stat-card .label { font-size: 11px; color: #8b949e; text-transform: uppercase; margin-top: 4px; }
        .footer {
            margin-top: 24px; padding-top: 16px; border-top: 1px solid #30363d;
            text-align: center; font-size: 12px; color: #484f58;
        }
        .refresh-btn {
            background: #21262d; border: 1px solid #30363d; color: #c9d1d9;
            padding: 6px 16px; border-radius: 6px; cursor: pointer; font-size: 13px;
        }
        .refresh-btn:hover { background: #30363d; }
        .last-updated { color: #8b949e; font-size: 12px; margin-top: 8px; }
    </style>
</head>
<body>
    <div class="header">
        <div>
            <h1>📊 QuickKitAI Rank Dashboard</h1>
            <div class="ts" id="timestamp">Loading...</div>
        </div>
        <div>
            <span id="statusBadge" class="status-badge badge-warn">⟳ Loading...</span>
            <button class="refresh-btn" onclick="refreshData()" style="margin-left:8px;">⟳ Refresh</button>
        </div>
    </div>

    <div class="link-row">
        <a href="{{ ops_url }}" target="_blank" class="link-btn">⚡ Ops Dashboard</a>
        <a href="/api/rankings" target="_blank" class="link-btn">📋 API (JSON)</a>
    </div>

    <!-- Stats -->
    <div class="stats-grid" id="statsGrid">
        <div class="stat-card"><div class="value" id="statKeywords">-</div><div class="label">Keywords</div></div>
        <div class="stat-card"><div class="value" id="statFound" style="color:#3fb950;">-</div><div class="label">Found</div></div>
        <div class="stat-card"><div class="value" id="statNotFound" style="color:#484f58;">-</div><div class="label">Not Found</div></div>
        <div class="stat-card"><div class="value" id="statSources">-</div><div class="label">Sources</div></div>
    </div>

    <div id="rankingsContent"></div>

    <div class="last-updated" id="lastUpdated"></div>
    <div class="footer">QuickKitAI Rank Dashboard · Auto-refresh every 60s · Port 8089</div>

    <script>
        let rankingData = null;

        async function apiCall(url) {
            try {
                const r = await fetch(url);
                return await r.json();
            } catch(e) {
                console.error('API error:', e);
                return null;
            }
        }

        function renderScoreBar(score) {
            if (score === null || score === undefined) return '<span style="color:#484f58;">—</span>';
            const pct = Math.round(score * 100);
            const cls = score >= 0.7 ? 'score-high' : (score >= 0.3 ? 'score-mid' : 'score-low');
            return `<div class="score-bar"><div class="score-fill ${cls}" style="width:${pct}%"></div></div>${(pct)}%`;
        }

        function renderRank(rank, found) {
            if (rank !== null && rank !== undefined) {
                return `<span class="rank-cell rank-found">#${rank}</span>`;
            }
            if (found) return `<span class="rank-cell rank-found">✓</span>`;
            return `<span class="rank-cell rank-not-found">—</span>`;
        }

        function renderTrend(keyword, source, trends) {
            if (!trends || !trends[keyword] || !trends[keyword][source]) return '';
            const t = trends[keyword][source];
            const cur = t.current;
            const best = t.best;
            if (cur === null) return '';
            let icon = '';
            if (best !== null && cur <= best) icon = ' <span class="trend-up">↑</span>';
            else if (best !== null && cur > best) icon = ' <span class="trend-down">↓</span>';
            else icon = ' <span class="trend-flat">→</span>';
            if (t.checks > 0) icon += ` <span style="color:#484f58;font-size:10px;">(${t.checks})</span>`;
            return icon;
        }

        function refreshData() {
            apiCall('/api/rankings').then(data => {
                if (!data) return;
                rankingData = data;

                // Stats
                document.getElementById('statKeywords').textContent = data.target_keywords.length;
                document.getElementById('statSources').textContent = data.sources.length;
                document.getElementById('statFound').textContent = data.stats.found;
                document.getElementById('statNotFound').textContent = data.stats.not_found;

                // Badge
                const badge = document.getElementById('statusBadge');
                if (data.stats.found > 0) {
                    badge.textContent = '● ' + data.stats.found + ' FOUND';
                    badge.className = 'status-badge badge-ok';
                } else {
                    badge.textContent = '● NO DATA';
                    badge.className = 'status-badge badge-warn';
                }

                // Timestamp
                document.getElementById('timestamp').textContent = 'Last check: ' + new Date(data.timestamp).toLocaleString();

                // Build tables per source
                const content = document.getElementById('rankingsContent');
                content.innerHTML = '';

                const sourceNames = {
                    'google': '🔍 Google', 'bing': '🔎 Bing',
                    'chatgpt': '🤖 ChatGPT', 'gemini': '✨ Gemini',
                    'perplexity': '🔮 Perplexity', 'claude': '🦊 Claude'
                };

                for (const src of data.sources) {
                    const srcDisplay = sourceNames[src] || src;
                    const srcId = 'llm_' + src; // LLM source keys
                    const srcReal = src;

                    // Build table
                    let tableHtml = `<div class="card"><h2>${srcDisplay}</h2><table>
                        <tr><th>Keyword</th><th>Rank</th><th>Trend</th><th>URL</th></tr>`;

                    let rowCount = 0;
                    for (const kw of data.target_keywords) {
                        // Check both direct source and llm_ prefix
                        let rec = null;
                        let trendInfo = null;
                        if (data.rankings[kw]) {
                            rec = data.rankings[kw][srcReal];
                            if (!rec) rec = data.rankings[kw]['llm_' + srcReal];
                        }
                        if (data.trends[kw]) {
                            trendInfo = data.trends[kw][srcReal];
                            if (!trendInfo) trendInfo = data.trends[kw]['llm_' + srcReal];
                        }

                        const found = rec ? rec.found : false;
                        const rank = rec ? rec.rank : null;
                        const url = rec ? rec.url : '';
                        const score = rec && rec.presence_score !== undefined ? rec.presence_score : null;

                        let rankDisplay = renderRank(rank, found);
                        let trendDisplay = '';
                        if (trendInfo) {
                            trendDisplay = renderTrend(kw, srcReal, data.trends) || renderTrend(kw, 'llm_' + srcReal, data.trends);
                        }

                        let urlDisplay = url ? `<a href="${url}" target="_blank" style="color:#58a6ff;font-size:11px;">link</a>` : '';

                        // For LLM sources, show score bar instead
                        if (src !== 'google' && src !== 'bing' && score !== null) {
                            rankDisplay = renderScoreBar(score);
                        }

                        tableHtml += `<tr>
                            <td class="keyword-cell">${kw}</td>
                            <td>${rankDisplay}</td>
                            <td style="font-size:13px;">${trendDisplay}</td>
                            <td>${urlDisplay}</td>
                        </tr>`;
                        rowCount++;
                    }

                    tableHtml += `</table><div style="color:#484f58;font-size:11px;margin-top:6px;">${rowCount} keywords</div></div>`;
                    content.innerHTML += tableHtml;
                }

                document.getElementById('lastUpdated').textContent = 'Last updated: ' + new Date().toLocaleString();
            });
        }

        // Auto-refresh every 60 seconds
        setInterval(refreshData, 60000);
        refreshData();
    </script>
</body>
</html>
"""


# ---------------------------------------------------------------------------
# Flask Routes
# ---------------------------------------------------------------------------
@app.route("/")
def dashboard():
    """Main dashboard page."""
    return render_template_string(DASHBOARD_HTML, ops_url=OPS_DASHBOARD_URL)


@app.route("/health")
def health():
    return jsonify({"status": "healthy", "service": "quickkitai-rank-dashboard", "port": 8089})


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main():
    import argparse
    parser = argparse.ArgumentParser(description="QuickKitAI Rank Dashboard")
    parser.add_argument("--port", type=int, default=8089, help="Port to listen on")
    parser.add_argument("--host", type=str, default="0.0.0.0", help="Host to bind to")
    args = parser.parse_args()

    logger.info("=" * 60)
    logger.info("QuickKitAI Rank Dashboard starting up")
    logger.info("Host: %s  Port: %d", args.host, args.port)
    logger.info("Ops Dashboard: %s", OPS_DASHBOARD_URL)
    logger.info("=" * 60)
    app.run(host=args.host, port=args.port, debug=False)


if __name__ == "__main__":
    main()
