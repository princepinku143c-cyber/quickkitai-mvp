"""Simple production dashboard server - serves static files + proxies API"""
import http.server
import urllib.request
import os
import sys

PORT = 8803
STATIC_DIR = '/opt/data/quickkitai_mvp/dashboard-react-deploy'
BACKEND = 'http://127.0.0.1:8802'

class DashboardHandler(http.server.SimpleHTTPRequestHandler):
    def do_GET(self):
        if self.path.startswith('/api/'):
            self.proxy_api()
        else:
            self.serve_static()
    
    def do_POST(self):
        if self.path.startswith('/api/'):
            self.proxy_api()
        else:
            self.send_error(405)
    
    def proxy_api(self):
        """Proxy API requests to backend"""
        try:
            url = f'{BACKEND}{self.path}'
            headers = {k: v for k, v in self.headers.items() if k.lower() not in ('host',)}
            
            if self.command == 'GET':
                req = urllib.request.Request(url, headers=headers)
            else:
                content_len = int(self.headers.get('Content-Length', 0))
                body = self.rfile.read(content_len) if content_len > 0 else b''
                req = urllib.request.Request(url, data=body, headers=headers, method=self.command)
            
            with urllib.request.urlopen(req, timeout=30) as resp:
                data = resp.read()
                self.send_response(resp.status)
                for k, v in resp.headers.items():
                    if k.lower() not in ('transfer-encoding', 'content-encoding', 'content-length'):
                        self.send_header(k, v)
                self.send_header('Content-Length', str(len(data)))
                self.end_headers()
                self.wfile.write(data)
        except Exception as e:
            self.send_response(502)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(f'{{"error":"{str(e)}"}}'.encode())
    
    def serve_static(self):
        """Serve static files"""
        path = self.path.split('?')[0]
        if path == '/':
            path = '/index.html'
        
        file_path = STATIC_DIR + path
        
        # SPA support - if file not found, serve index.html
        if not os.path.isfile(file_path) or not os.path.exists(file_path):
            file_path = STATIC_DIR + '/index.html'
        
        if os.path.isfile(file_path):
            ext = os.path.splitext(file_path)[1]
            content_types = {
                '.html': 'text/html',
                '.js': 'application/javascript',
                '.css': 'text/css',
                '.json': 'application/json',
                '.png': 'image/png',
                '.jpg': 'image/jpeg',
                '.svg': 'image/svg+xml',
                '.ico': 'image/x-icon',
                '.woff': 'font/woff',
                '.woff2': 'font/woff2',
            }
            ct = content_types.get(ext, 'application/octet-stream')
            
            with open(file_path, 'rb') as f:
                data = f.read()
            
            self.send_response(200)
            self.send_header('Content-Type', ct)
            self.send_header('Content-Length', str(len(data)))
            self.send_header('Cache-Control', 'no-cache')
            self.end_headers()
            self.wfile.write(data)
        else:
            self.send_response(404)
            self.end_headers()

if __name__ == '__main__':
    os.chdir(STATIC_DIR)
    server = http.server.HTTPServer(('0.0.0.0', PORT), DashboardHandler)
    print(f'Dashboard server running on http://0.0.0.0:{PORT}')
    sys.stdout.flush()
    server.serve_forever()
