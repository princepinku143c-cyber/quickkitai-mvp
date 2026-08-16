#!/usr/bin/env python3
"""
CRM Agent - Twenty CRM integration, deal management, contact operations
"""
import asyncio
import json
from datetime import datetime, timedelta
from typing import Dict, List, Any, Optional
import sqlite3
import httpx

DB_PATH = "/opt/data/quickkitai_mvp/analytics.db"
TWENTY_GRAPHQL = "http://127.0.0.1:3000/graphql"
TWENTY_API_KEY = "twenty_api_key_placeholder"  # Will be loaded from vault

class CRMAgent:
    def __init__(self):
        self.graphql_url = TWENTY_GRAPHQL
        self.headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {TWENTY_API_KEY}"
        }
    
    async def execute_graphql(self, query: str, variables: dict = None) -> dict:
        """Execute GraphQL query against Twenty CRM"""
        async with httpx.AsyncClient(timeout=30.0) as client:
            try:
                resp = await client.post(self.graphql_url, json={"query": query, "variables": variables or {}}, headers=self.headers)
                return resp.json()
            except Exception as e:
                return {"errors": [{"message": str(e)}]}
    
    async def get_companies(self, limit: int = 50, offset: int = 0) -> List[Dict]:
        query = """
        query GetCompanies($first: Int, $skip: Int) {
            companies(first: $first, skip: $skip) {
                edges { node { id name domain description createdAt updatedAt } }
                pageInfo { hasNextPage endCursor }
                totalCount
            }
        }
        """
        result = await self.execute_graphql(query, {"first": limit, "skip": offset})
        if "errors" in result:
            return []
        companies = []
        for edge in result.get("data", {}).get("companies", {}).get("edges", []):
            companies.append(edge["node"])
        return companies
    
    async def get_people(self, limit: int = 50, offset: int = 0) -> List[Dict]:
        query = """
        query GetPeople($first: Int, $skip: Int) {
            people(first: $first, skip: $skip) {
                edges { node { id firstName lastName email phone company { name } createdAt updatedAt } }
                pageInfo { hasNextPage endCursor }
                totalCount
            }
        }
        """
        result = await self.execute_graphql(query, {"first": limit, "skip": offset})
        if "errors" in result:
            return []
        people = []
        for edge in result.get("data", {}).get("people", {}).get("edges", []):
            node = edge["node"]
            people.append({
                "id": node["id"],
                "name": f"{node['firstName']} {node['lastName']}".strip(),
                "email": node.get("email"),
                "phone": node.get("phone"),
                "company": node.get("company", {}).get("name") if node.get("company") else None,
                "created_at": node.get("createdAt"),
                "updated_at": node.get("updatedAt")
            })
        return people
    
    async def get_opportunities(self, limit: int = 50, offset: int = 0) -> List[Dict]:
        query = """
        query GetOpportunities($first: Int, $skip: Int) {
            opportunities(first: $first, skip: $skip) {
                edges { 
                    node { 
                        id name value stage { name } 
                        person { firstName lastName email } 
                        company { name }
                        createdAt updatedAt closeDate
                    } 
                }
                pageInfo { hasNextPage endCursor }
                totalCount
            }
        }
        """
        result = await self.execute_graphql(query, {"first": limit, "skip": offset})
        if "errors" in result:
            return []
        opportunities = []
        for edge in result.get("data", {}).get("opportunities", {}).get("edges", []):
            node = edge["node"]
            opportunities.append({
                "id": node["id"],
                "name": node["name"],
                "value": node.get("value", 0),
                "stage": node.get("stage", {}).get("name", "unknown"),
                "contact": f"{node.get('person', {}).get('firstName', '')} {node.get('person', {}).get('lastName', '')}".strip(),
                "contact_email": node.get('person', {}).get('email'),
                "company": node.get("company", {}).get("name"),
                "created_at": node.get("createdAt"),
                "updated_at": node.get("updatedAt"),
                "close_date": node.get("closeDate")
            })
        return opportunities
    
    async def create_opportunity(self, name: str, value: float, stage: str, person_id: str, company_id: str = None) -> Dict:
        mutation = """
        mutation CreateOpportunity($input: CreateOpportunityInput!) {
            createOpportunity(input: $input) { id name value stage { name } createdAt }
        }
        """
        variables = {
            "input": {
                "name": name,
                "value": value,
                "stage": stage,
                "person": person_id,
                "company": company_id
            }
        }
        result = await self.execute_graphql(mutation, variables)
        if "errors" in result:
            return {"error": result["errors"][0]["message"]}
        return result.get("data", {}).get("createOpportunity", {})
    
    async def update_opportunity(self, opportunity_id: str, updates: dict) -> Dict:
        mutation = """
        mutation UpdateOpportunity($id: ID!, $input: UpdateOpportunityInput!) {
            updateOpportunity(id: $id, input: $input) { id name value stage { name } updatedAt }
        }
        """
        variables = {"id": opportunity_id, "input": updates}
        result = await self.execute_graphql(mutation, variables)
        if "errors" in result:
            return {"error": result["errors"][0]["message"]}
        return result.get("data", {}).get("updateOpportunity", {})
    
    async def search(self, query: str, types: List[str] = None) -> Dict:
        """Global search across companies, people, opportunities"""
        if types is None:
            types = ["companies", "people", "opportunities"]
        
        results = {}
        if "companies" in types:
            companies = await self.get_companies(limit=20)
            results["companies"] = [c for c in companies if query.lower() in c.get("name", "").lower() or query.lower() in (c.get("domain") or "").lower()]
        
        if "people" in types:
            people = await self.get_people(limit=20)
            results["people"] = [p for p in people if query.lower() in p.get("name", "").lower() or query.lower() in (p.get("email") or "").lower()]
        
        if "opportunities" in types:
            opps = await self.get_opportunities(limit=20)
            results["opportunities"] = [o for o in opps if query.lower() in o.get("name", "").lower() or query.lower() in (o.get("company") or "").lower()]
        
        return results
    
    def get_cached_data(self, data_type: str, limit: int = 50) -> List[Dict]:
        """Get cached data from local SQLite"""
        conn = sqlite3.connect(DB_PATH)
        conn.row_factory = sqlite3.Row
        c = conn.cursor()
        
        if data_type == "companies":
            c.execute("SELECT * FROM crm_companies ORDER BY updated_at DESC LIMIT ?", (limit,))
        elif data_type == "people":
            c.execute("SELECT * FROM crm_people ORDER BY updated_at DESC LIMIT ?", (limit,))
        elif data_type == "opportunities":
            c.execute("SELECT * FROM crm_opportunities ORDER BY updated_at DESC LIMIT ?", (limit,))
        else:
            conn.close()
            return []
        
        rows = c.fetchall()
        conn.close()
        return [dict(row) for row in rows]
    
    def cache_data(self, data_type: str, data: List[Dict]):
        """Cache CRM data locally"""
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        
        if data_type == "companies":
            c.execute("DELETE FROM crm_companies")
            for item in data:
                c.execute("""INSERT INTO crm_companies (id, name, domain, description, created_at, updated_at, cached_at)
                            VALUES (?, ?, ?, ?, ?, ?, ?)""",
                         (item.get("id"), item.get("name"), item.get("domain"), item.get("description"),
                          item.get("createdAt"), item.get("updatedAt"), datetime.now().isoformat()))
        
        elif data_type == "people":
            c.execute("DELETE FROM crm_people")
            for item in data:
                c.execute("""INSERT INTO crm_people (id, name, email, phone, company, created_at, updated_at, cached_at)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                         (item.get("id"), item.get("name"), item.get("email"), item.get("phone"),
                          item.get("company"), item.get("created_at"), item.get("updated_at"), datetime.now().isoformat()))
        
        elif data_type == "opportunities":
            c.execute("DELETE FROM crm_opportunities")
            for item in data:
                c.execute("""INSERT INTO crm_opportunities (id, name, value, stage, contact, contact_email, company, created_at, updated_at, close_date, cached_at)
                            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                         (item.get("id"), item.get("name"), item.get("value"), item.get("stage"),
                          item.get("contact"), item.get("contact_email"), item.get("company"),
                          item.get("created_at"), item.get("updated_at"), item.get("close_date"), datetime.now().isoformat()))
        
        conn.commit()
        conn.close()

# ============================================================
# AGENT ENTRY POINT
# ============================================================
async def handle_event(event: str, payload: dict) -> dict:
    agent = CRMAgent()
    
    if event == "crm.get_companies":
        limit = payload.get("limit", 50)
        use_cache = payload.get("use_cache", True)
        if use_cache:
            data = agent.get_cached_data("companies", limit)
            if data:
                return {"companies": data, "source": "cache"}
        data = await agent.get_companies(limit)
        if data:
            agent.cache_data("companies", data)
        return {"companies": data, "source": "api"}
    
    elif event == "crm.get_people":
        limit = payload.get("limit", 50)
        use_cache = payload.get("use_cache", True)
        if use_cache:
            data = agent.get_cached_data("people", limit)
            if data:
                return {"people": data, "source": "cache"}
        data = await agent.get_people(limit)
        if data:
            agent.cache_data("people", data)
        return {"people": data, "source": "api"}
    
    elif event == "crm.get_opportunities":
        limit = payload.get("limit", 50)
        use_cache = payload.get("use_cache", True)
        if use_cache:
            data = agent.get_cached_data("opportunities", limit)
            if data:
                return {"opportunities": data, "source": "cache"}
        data = await agent.get_opportunities(limit)
        if data:
            agent.cache_data("opportunities", data)
        return {"opportunities": data, "source": "api"}
    
    elif event == "crm.create_opportunity":
        name = payload.get("name")
        value = payload.get("value", 0)
        stage = payload.get("stage", "new")
        person_id = payload.get("person_id")
        company_id = payload.get("company_id")
        if not name or not person_id:
            return {"error": "name and person_id required"}
        result = await agent.create_opportunity(name, value, stage, person_id, company_id)
        return result
    
    elif event == "crm.update_opportunity":
        opp_id = payload.get("opportunity_id")
        updates = payload.get("updates", {})
        if not opp_id:
            return {"error": "opportunity_id required"}
        result = await agent.update_opportunity(opp_id, updates)
        return result
    
    elif event == "crm.search":
        query = payload.get("query", "")
        types = payload.get("types")
        if not query:
            return {"error": "query required"}
        results = await agent.search(query, types)
        return {"results": results}
    
    elif event == "crm.sync":
        companies = await agent.get_companies(100)
        people = await agent.get_people(100)
        opportunities = await agent.get_opportunities(100)
        
        if companies: agent.cache_data("companies", companies)
        if people: agent.cache_data("people", people)
        if opportunities: agent.cache_data("opportunities", opportunities)
        
        return {
            "synced": True,
            "companies": len(companies),
            "people": len(people),
            "opportunities": len(opportunities),
            "timestamp": datetime.now().isoformat()
        }
    
    return {"error": f"Unknown event: {event}"}

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1:
        event = sys.argv[1]
        payload = json.loads(sys.argv[2]) if len(sys.argv) > 2 else {}
        result = asyncio.run(handle_event(event, payload))
        print(json.dumps(result))
