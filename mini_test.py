import http.server, threading, time, urllib.request

class S(http.server.BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header('Content-Type', 'text/plain')
        self.end_headers()
        self.wfile.write(b'OK')
    def log_message(self, *a): pass

s = http.server.HTTPServer(('127.0.0.1', 8900), S)
threading.Thread(target=s.serve_forever, daemon=True).start()
time.sleep(1)
r = urllib.request.urlopen('http://127.0.0.1:8900/')
print("LOCAL_TEST:", r.read().decode())
s.shutdown()
