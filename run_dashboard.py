import socket
import uvicorn
import dashboard_full

class ReuseConfig(uvicorn.Config):
    def configure_socket(self):
        sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        try:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEPORT, 1)
        except (AttributeError, OSError):
            pass
        sock.bind((self.host, self.port))
        sock.listen(self.backlog)
        sock.set_inheritable(True)
        self.sock = sock

if __name__ == "__main__":
    # Multi-worker for load handling (4 workers = better concurrency)
    config = ReuseConfig(
        app=dashboard_full.app,
        host="0.0.0.0",
        port=8803,
        workers=1,
        log_level="info",
    )
    server = uvicorn.Server(config)
    server.run()
