#!/usr/bin/env python3
"""
Conversion Agent - Funnel analytics, lead scoring, conversion optimization
"""
import asyncio
import json
from datetime import datetime, timedelta
from typing import Dict, List, Any
import sqlite3
import httpx

DB_PATH = "/opt/data/quickkitai_mvp/analytics.db"

class ConversionAgent:
    def __init__(self):
        self.agent_manager_url = "http://127.0.0.1:8087"
        self.crm_url = "http://127.0.0.1:3000"
    
    def get_funnel_stages(self) -> List[Dict]:
        """Standard sales funnel stages"""
        return [
            {"stage": "leads", "label": "📥 Leads", "order": 1, "color": "#58a6ff"},
            {"stage": "contacted", "label": "📞 Contacted", "order": 2, "color": "#8b949e"},
            {"stage": "qualified", "label": "✅ Qualified", "order": 3, "color": "#d29922"},
            {"stage": "proposal", "label": "📄 Proposal Sent", "order": 4, "color": "#a371f7"},
            {"stage": "negotiation", "label": "🤝 Negotiation", "order": 5, "color": "#f85149"},
            {"stage": "closed_won", "label": "🎉 Closed Won", "order": 6, "color": "#3fb950"},
            {"stage": "closed_lost", "label": "❌ Closed Lost", "order": 7, "color": "#6a737d"}
        ]
    
    def calculate_conversion_rates(self, counts: Dict[str, int]) -> Dict[str, float]:
        """Calculate conversion rates between stages"""
        stages = ["leads", "contacted", "qualified", "proposal", "negotiation", "closed_won"]
        rates = {}
        for i in range(len(stages) - 1):
            current = stages[i]
            next_stage = stages[i + 1]
            if counts.get(current, 0) > 0:
                rates[f"{current}_to_{next_stage}"] = round(counts.get(next_stage, 0) / counts[current] * 100, 1)
            else:
                rates[f"{current}_to_{next_stage}"] = 0
        return rates
    
    def get_lead_velocity(self, days: int = 30) -> Dict:
        """Calculate lead velocity rate"""
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        since = (datetime.now() - timedelta(days=days)).isoformat()
        
        # Get leads created per day
        c.execute("""
            SELECT date(timestamp) as day, COUNT(*) as count
            FROM conversion_metrics 
            WHERE stage = 'leads' AND timestamp > ?
            GROUP BY date(timestamp)
            ORDER BY day
        """, (since,))
        daily_leads = c.fetchall()
        conn.close()
        
        if len(daily_leads) < 2:
            return {"velocity": 0, "trend": "insufficient_data"}
        
        # Simple linear trend
        counts = [row[1] for row in daily_leads]
        velocity = sum(counts) / len(counts)  # avg per day
        
        # Compare first half vs second half
        mid = len(counts) // 2
        first_half = sum(counts[:mid]) / max(mid, 1)
        second_half = sum(counts[mid:]) / max(len(counts) - mid, 1)
        
        if second_half > first_half * 1.1:
            trend = "growing"
        elif second_half < first_half * 0.9:
            trend = "declining"
        else:
            trend = "stable"
        
        return {
            "avg_daily_leads": round(velocity, 1),
            "trend": trend,
            "daily_breakdown": [{"day": row[0], "count": row[1]} for row in daily_leads]
        }
    
    def get_source_attribution(self) -> List[Dict]:
        """Get lead sources attribution (mock - would query CRM)"""
        return [
            {"source": "Organic Search", "leads": 45, "conversion_rate": 12.5, "revenue": 125000},
            {"source": "Paid Ads", "leads": 30, "conversion_rate": 8.3, "revenue": 85000},
            {"source": "Referral", "leads": 15, "conversion_rate": 25.0, "revenue": 150000},
            {"source": "Email Campaign", "leads": 20, "conversion_rate": 10.0, "revenue": 60000},
            {"source": "Social Media", "leads": 25, "conversion_rate": 6.0, "revenue": 45000},
            {"source": "Direct", "leads": 10, "conversion_rate": 15.0, "revenue": 50000}
        ]
    
    async def sync_from_crm(self) -> Dict:
        """Sync funnel data from Twenty CRM"""
        try:
            # This would use Twenty GraphQL API
            # For now, return mock data
            stages = self.get_funnel_stages()
            mock_counts = {"leads": 120, "contacted": 95, "qualified": 65, "proposal": 40, "negotiation": 22, "closed_won": 15, "closed_lost": 8}
            
            result = []
            for stage in stages:
                count = mock_counts.get(stage["stage"], 0)
                conv_rate = round(count / mock_counts["leads"] * 100, 1) if mock_counts["leads"] > 0 else 0
                result.append({
                    "stage": stage["stage"],
                    "label": stage["label"],
                    "count": count,
                    "conversion_rate": conv_rate,
                    "color": stage["color"]
                })
            
            return {"funnel": result, "conversion_rates": self.calculate_conversion_rates(mock_counts), "synced_at": datetime.now().isoformat()}
        except Exception as e:
            return {"error": str(e)}

# ============================================================
# AGENT ENTRY POINT
# ============================================================
async def handle_event(event: str, payload: dict) -> dict:
    agent = ConversionAgent()
    
    if event == "conversion.get_funnel":
        return await agent.sync_from_crm()
    
    elif event == "conversion.get_velocity":
        days = payload.get("days", 30)
        return {"velocity": agent.get_lead_velocity(days)}
    
    elif event == "conversion.get_attribution":
        return {"attribution": agent.get_source_attribution()}
    
    elif event == "conversion.get_stages":
        return {"stages": agent.get_funnel_stages()}
    
    elif event == "conversion.calculate_rates":
        counts = payload.get("counts", {})
        return {"rates": agent.calculate_conversion_rates(counts)}
    
    return {"error": f"Unknown event: {event}"}

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        event = sys.argv[1]
        payload = json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}
        result = asyncio.run(handle_event(event, payload))
        print(json.dumps(result))
