"""Auto-generated QuickKitAI agent scaffold for testagent_debug1."""

class TestagentDebug1:
    def __init__(self):
        self.name = "testagent_debug1"

    def handle_event(self, event, payload, source="api"):
        return {
            "status": "ok",
            "agent": self.name,
            "event": event,
            "payload": payload,
            "source": source,
        }

async def handle_event(event, payload, source="api"):
    return TestagentDebug1().handle_event(event, payload, source)
