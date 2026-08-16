from faster_whisper import WhisperModel
from http.server import HTTPServer, BaseHTTPRequestHandler
import json, io, os

MODEL = WhisperModel("tiny", device="cpu", compute_type="int8")

class STTHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        if self.path != "/v1/audio/transcriptions":
            self.send_response(404)
            self.end_headers()
            return
        length = int(self.headers.get("Content-Length", 0))
        data = self.rfile.read(length)
        tmp = "/tmp/stt_input.ogg"
        with open(tmp, "wb") as f:
            f.write(data)
        segments, info = MODEL.transcribe(tmp, beam_size=5, vad_filter=True)
        text = " ".join([s.text.strip() for s in segments if s.text.strip()])
        os.remove(tmp)
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps({"text": text, "language": info.language}).encode())

    def log_message(self, format, *args):
        pass

if __name__ == "__main__":
    HTTPServer(("127.0.0.1", 9901), STTHandler).serve_forever()
