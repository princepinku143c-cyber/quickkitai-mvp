#!/usr/bin/env python3
"""
Agent Factory API Endpoints
===========================
Integrates Agent Factory with dashboard_full.py backend
"""

from flask import request, jsonify
import sys
sys.path.insert(0, '/opt/data/quickkitai_mvp/agents_factory')
from core import AgentFactory, AgentFactoryChat, AgentDefinition, AgentStatus, AgentType

# Initialize factory
factory = AgentFactory()
chat_interface = AgentFactoryChat(factory)

def register_agent_factory_routes(app):
    """Register all Agent Factory API routes"""
    
    @app.route("/api/factory/agents", methods=["GET"])
    def api_list_agents():
        """List all agents with optional status filter"""
        status = request.args.get("status")
        agents = factory.list_agents(AgentStatus(status) if status else None)
        return jsonify({"agents": agents, "count": len(agents)})
    
    @app.route("/api/factory/agents", methods=["POST"])
    def api_create_agent():
        """Create agent from prompt or template"""
        data = request.get_json()
        if not data:
            return jsonify({"error": "JSON body required"}), 400
        
        prompt = data.get("prompt")
        template = data.get("template")
        customizations = data.get("customizations", {})
        
        if template:
            agent = factory.create_agent_from_template(template, customizations)
        elif prompt:
            result = chat_interface.process_message("api_user", f"/new {prompt}")
            if "error" in result:
                return jsonify(result), 400
            agent = factory.get_agent(result["agent_id"])
        else:
            return jsonify({"error": "prompt or template required"}), 400
        
        return jsonify({
            "success": True,
            "agent": _agent_to_dict(agent)
        })
    
    @app.route("/api/factory/agents/<agent_id>", methods=["GET"])
    def api_get_agent(agent_id):
        """Get agent details"""
        agent = factory.get_agent(agent_id)
        if not agent:
            return jsonify({"error": "Agent not found"}), 404
        return jsonify(_agent_to_dict(agent))
    
    @app.route("/api/factory/agents/<agent_id>", methods=["PATCH"])
    def api_update_agent(agent_id):
        """Update agent"""
        data = request.get_json()
        if not data:
            return jsonify({"error": "JSON body required"}), 400
        
        agent = factory.update_agent(agent_id, data)
        if not agent:
            return jsonify({"error": "Agent not found"}), 404
        
        return jsonify(_agent_to_dict(agent))
    
    @app.route("/api/factory/agents/<agent_id>/tools", methods=["POST"])
    def api_manage_tools(agent_id):
        """Add/remove tools"""
        data = request.get_json()
        action = data.get("action", "add")
        tools = data.get("tools", [])
        
        agent = factory.update_agent_tools(agent_id, tools, action)
        if not agent:
            return jsonify({"error": "Agent not found"}), 404
        
        return jsonify({"tools": [t.__dict__ for t in agent.tools]})
    
    @app.route("/api/factory/agents/<agent_id>/memory", methods=["GET", "POST", "DELETE"])
    def api_manage_memory(agent_id):
        """Manage agent memory"""
        if request.method == "GET":
            key = request.args.get("key")
            if key:
                value = factory.get_agent_memory(agent_id, key)
                return jsonify({"key": key, "value": value})
            agent = factory.get_agent(agent_id)
            return jsonify({"memory": agent.memory.__dict__ if agent.memory else {}})
        
        elif request.method == "POST":
            data = request.get_json()
            key = data.get("key")
            value = data.get("value")
            if not key:
                return jsonify({"error": "key required"}), 400
            factory.set_agent_memory(agent_id, key, value)
            return jsonify({"success": True, "key": key})
        
        elif request.method == "DELETE":
            key = request.args.get("key")
            if not key:
                return jsonify({"error": "key required"}), 400
            factory.delete_agent_memory(agent_id, key)
            return jsonify({"success": True, "key": key})
    
    @app.route("/api/factory/agents/<agent_id>/workflow", methods=["GET", "POST"])
    def api_manage_workflow(agent_id):
        """Manage agent workflow"""
        agent = factory.get_agent(agent_id)
        if not agent:
            return jsonify({"error": "Agent not found"}), 404
        
        if request.method == "GET":
            return jsonify({"workflow": agent.workflow.__dict__ if agent.workflow else None})
        
        data = request.get_json()
        # Workflow update logic here
        return jsonify({"success": True, "message": "Workflow updated"})
    
    @app.route("/api/factory/agents/<agent_id>/history", methods=["GET"])
    def api_get_history(agent_id):
        """Get agent history timeline"""
        limit = int(request.args.get("limit", 50))
        history = factory.get_agent_history(agent_id, limit)
        return jsonify({"history": history})
    
    @app.route("/api/factory/agents/<agent_id>/logs", methods=["GET"])
    def api_get_logs(agent_id):
        """Get agent logs (live terminal)"""
        limit = int(request.args.get("limit", 100))
        logs = factory.get_agent_logs(agent_id, limit)
        return jsonify({"logs": logs})
    
    @app.route("/api/factory/agents/<agent_id>/test", methods=["POST"])
    def api_test_agent(agent_id):
        """Test agent with input"""
        data = request.get_json()
        test_input = data.get("input", "Hello, test message")
        
        result = factory.test_agent(agent_id, test_input)
        return jsonify(result)
    
    @app.route("/api/factory/agents/<agent_id>/deploy", methods=["POST"])
    def api_deploy_agent(agent_id):
        """Deploy agent to production"""
        result = factory.deploy_agent(agent_id)
        return jsonify(result)
    
    @app.route("/api/factory/agents/<agent_id>/inspect", methods=["GET"])
    def api_inspect_agent(agent_id):
        """Full agent inspector"""
        inspection = factory.inspect_agent(agent_id)
        return jsonify(inspection)
    
    @app.route("/api/factory/agents/<agent_id>/suggest", methods=["GET"])
    def api_ai_suggestions(agent_id):
        """AI optimization suggestions"""
        suggestions = factory.get_ai_suggestions(agent_id)
        return jsonify({"suggestions": suggestions})
    
    @app.route("/api/factory/templates", methods=["GET"])
    def api_list_templates():
        """List available templates"""
        return jsonify({"templates": factory.list_templates()})
    
    @app.route("/api/factory/slash", methods=["POST"])
    def api_slash_command():
        """Execute slash command"""
        data = request.get_json()
        command = data.get("command", "")
        context = data.get("context", {})
        
        result = chat_interface.process_message("api_user", command, context)
        return jsonify(result)
    
    @app.route("/api/factory/chat", methods=["POST"])
    def api_chat():
        """Chat interface - natural language or slash commands"""
        data = request.get_json()
        message = data.get("message", "")
        context = data.get("context", {})
        
        result = chat_interface.process_message("api_user", message, context)
        return jsonify(result)
    
    @app.route("/api/factory/help", methods=["GET"])
    def api_help():
        """Get help for all commands"""
        return jsonify(chat_interface.get_help())
    
    @app.route("/api/factory/global-memory", methods=["GET", "POST"])
    def api_global_memory():
        """Manage global memory"""
        if request.method == "GET":
            key = request.args.get("key")
            if key:
                value = factory.get_global_memory(key)
                return jsonify({"key": key, "value": value})
            # List all global memory
            with sqlite3.connect(factory.db_path) as conn:
                conn.row_factory = sqlite3.Row
                rows = conn.execute("SELECT * FROM global_memory").fetchall()
                return jsonify({"memory": [dict(r) for r in rows]})
        
        data = request.get_json()
        key = data.get("key")
        value = data.get("value")
        category = data.get("category", "general")
        
        if not key or value is None:
            return jsonify({"error": "key and value required"}), 400
        
        factory.set_global_memory(key, value, category)
        return jsonify({"success": True})

def _agent_to_dict(agent: AgentDefinition) -> dict:
    """Convert AgentDefinition to dictionary"""
    if not agent:
        return None
    
    return {
        "id": agent.id,
        "name": agent.name,
        "description": agent.description,
        "type": agent.type.value,
        "status": agent.status.value,
        "system_prompt": agent.system_prompt,
        "model": agent.model,
        "temperature": agent.temperature,
        "max_tokens": agent.max_tokens,
        "tools": [t.__dict__ for t in agent.tools],
        "telegram_enabled": agent.telegram_enabled,
        "whatsapp_enabled": agent.whatsapp_enabled,
        "crm_enabled": agent.crm_enabled,
        "workflow": agent.workflow.__dict__ if agent.workflow else None,
        "memory": agent.memory.__dict__ if agent.memory else None,
        "created_at": agent.created_at,
        "updated_at": agent.updated_at,
        "deployed_at": agent.deployed_at,
        "created_by": agent.created_by,
        "version": agent.version,
        "execution_count": agent.execution_count,
        "last_execution": agent.last_execution,
        "last_error": agent.last_error,
        "total_tokens": agent.total_tokens,
        "total_cost": agent.total_cost,
    }

import sqlite3

if __name__ == "__main__":
    # Test factory
    f = AgentFactory()
    print("Agent Factory initialized")
    print("Templates:", f.list_templates())