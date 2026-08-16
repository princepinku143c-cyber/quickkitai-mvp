"""Auto-generated QuickKitAI agent scaffold for greeting_agent."""

class GreetingAgent:
    def __init__(self):
        self.name = "greeting_agent"

    def handle_event(self, event, payload, source="api"):
        return {
            "status": "ok",
            "agent": self.name,
            "event": event,
            "payload": payload,
            "source": source,
        }

async def handle_event(event, payload, source="api"):
    return GreetingAgent().handle_event(event, payload, source)
