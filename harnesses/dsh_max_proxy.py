#!/usr/bin/env python3
"""Anthropic /v1/messages streaming proxy for official DeepSeek Harness (sdk-minimal) at reasoning_effort=max.
Preserves full adaptive/max thinking, streams SSE without buffering."""
import argparse, http.client, json, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

class FastServer(ThreadingHTTPServer):
    request_queue_size = 128
    daemon_threads = True
    allow_reuse_address = True

def make_handler(upstream: str, effort: str, model_override: str, api_key: str):
    u = urlparse(upstream)
    u_host = u.hostname or "127.0.0.1"
    u_port = u.port or (443 if u.scheme == "https" else 80)
    use_ssl = (u.scheme == "https")
    base_path = u.path.rstrip("/")

    class Proxy(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        def log_message(self, *a): pass

        def _fwd(self, method: str):
            n = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(n) if n else b""
            is_stream = False
            if method == "POST" and ("/messages" in self.path) and not self.path.endswith("/count_tokens") and raw:
                try:
                    d = json.loads(raw)
                    if model_override:
                        d["model"] = model_override
                    is_stream = bool(d.get("stream", False))
                    if effort:
                        d["thinking"] = {"type": "adaptive"}
                        oc = d.get("output_config") if isinstance(d.get("output_config"), dict) else {}
                        oc["effort"] = effort
                        d["output_config"] = oc
                    if int(d.get("max_tokens") or 0) < 49152:
                        d["max_tokens"] = 49152
                    raw = json.dumps(d).encode("utf-8")
                except Exception:
                    pass

            hdrs = {
                "Content-Type": self.headers.get("Content-Type", "application/json"),
                "Authorization": f"Bearer {api_key}",
                "x-api-key": api_key,
                "User-Agent": "curl/8.7.1",
                "Connection": "close",
            }
            if self.headers.get("anthropic-version"):
                hdrs["anthropic-version"] = self.headers.get("anthropic-version")
            if self.headers.get("anthropic-beta"):
                hdrs["anthropic-beta"] = self.headers.get("anthropic-beta")
            req_path = self.path
            if base_path and not req_path.startswith(base_path):
                req_path = base_path + (req_path if req_path.startswith("/") else "/" + req_path)
            elif not base_path and not req_path.startswith("/v1/"):
                req_path = "/v1" + (req_path if req_path.startswith("/") else "/" + req_path)

            for attempt in range(4):
                conn = None
                try:
                    conn = (http.client.HTTPSConnection if use_ssl else http.client.HTTPConnection)(u_host, u_port, timeout=600)
                    conn.request(method, req_path, body=raw if method == "POST" else None, headers=hdrs)
                    resp = conn.getresponse()
                    if not is_stream:
                        body = resp.read()
                        self.send_response(resp.status)
                        self.send_header("Content-Type", resp.headers.get("Content-Type", "application/json"))
                        self.send_header("Content-Length", str(len(body)))
                        self.send_header("Connection", "close")
                        self.end_headers()
                        self.wfile.write(body)
                        return
                    self.send_response(resp.status)
                    self.send_header("Content-Type", resp.headers.get("Content-Type", "text/event-stream"))
                    self.send_header("Cache-Control", "no-cache")
                    self.send_header("Connection", "close")
                    self.end_headers()
                    while True:
                        chunk = resp.read(4096)
                        if not chunk:
                            break
                        self.wfile.write(chunk)
                        self.wfile.flush()
                    return
                except Exception as e:
                    if attempt == 3:
                        err = json.dumps({"error": str(e)}).encode()
                        self.send_response(502)
                        self.send_header("Content-Type", "application/json")
                        self.send_header("Content-Length", str(len(err)))
                        self.send_header("Connection", "close")
                        self.end_headers()
                        self.wfile.write(err)
                        return
                    time.sleep(1.5 * (attempt + 1))
                finally:
                    if conn:
                        try: conn.close()
                        except Exception: pass

        def do_GET(self): self._fwd("GET")
        def do_POST(self): self._fwd("POST")
    return Proxy

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--listen", type=int, required=True)
    ap.add_argument("--bind", default="127.0.0.1")
    ap.add_argument("--upstream", required=True)
    ap.add_argument("--effort", default="max")
    ap.add_argument("--model", default="DeepSeek-V4.1-Flash-1214")
    ap.add_argument("--api-key", default=os.environ.get("EVAL_API_KEY", "<API_KEY>"))
    a = ap.parse_args()
    FastServer((a.bind, a.listen), make_handler(a.upstream, a.effort, a.model, a.api_key)).serve_forever()
