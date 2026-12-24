#!/usr/bin/env python3
"""HTTPS Streaming Anthropic /v1/messages Proxy for competitor APIs (zero keys on disk).
Identical thinking_budget=16384 normalization & SSE streaming passthrough as anthropic_proxy.py."""
import argparse, http.client, json, os, ssl, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

class FastServer(ThreadingHTTPServer):
    request_queue_size = 128
    daemon_threads = True
    allow_reuse_address = True

def make_handler(upstream_base: str, model_id: str, api_key: str, thinking_budget: int):
    u = urlparse(upstream_base)
    is_https = (u.scheme == 'https')
    host = u.hostname
    port = u.port or (443 if is_https else 80)
    base_prefix = u.path.rstrip('/')
    ssl_ctx = ssl.create_default_context() if is_https else None

    class Proxy(BaseHTTPRequestHandler):
        protocol_version = 'HTTP/1.1'
        def log_message(self, *a): pass

        def _connect(self):
            if is_https:
                return http.client.HTTPSConnection(host, port, timeout=600, context=ssl_ctx)
            return http.client.HTTPConnection(host, port, timeout=600)

        def _fwd(self, method: str):
            n = int(self.headers.get('Content-Length', '0'))
            raw = self.rfile.read(n) if n else b''
            is_stream = False
            if method == 'POST' and ('/messages' in self.path) and not self.path.endswith('/count_tokens') and raw:
                try:
                    d = json.loads(raw)
                    d['model'] = model_id
                    is_stream = bool(d.get('stream', False))
                    if thinking_budget > 0:
                        mt = int(d.get('max_tokens') or 16384)
                        if mt <= thinking_budget:
                            mt = max(mt, thinking_budget + 16384)
                        d['max_tokens'] = mt
                        d['thinking'] = {'type': 'enabled', 'budget_tokens': thinking_budget}
                    raw = json.dumps(d).encode('utf-8')
                except Exception:
                    pass

            req_path = self.path
            if base_prefix and not req_path.startswith(base_prefix):
                if req_path.startswith('/v1/'):
                    req_path = base_prefix + req_path[3:]
                else:
                    req_path = base_prefix + req_path

            hdrs = {
                'Host': host,
                'Content-Type': self.headers.get('Content-Type', 'application/json'),
                'Authorization': f'Bearer {api_key}',
                'x-api-key': api_key,
                'anthropic-version': self.headers.get('anthropic-version', '2023-06-01'),
                'User-Agent': 'curl/8.7.1',
                'Connection': 'close',
            }
            if self.headers.get('anthropic-beta'):
                hdrs['anthropic-beta'] = self.headers.get('anthropic-beta')

            if not is_stream:
                for attempt in range(4):
                    conn = None
                    try:
                        conn = self._connect()
                        conn.request(method, req_path, body=raw if method == 'POST' else None, headers=hdrs)
                        resp = conn.getresponse()
                        body = resp.read()
                        if resp.status in (429, 500, 502, 503, 504) and attempt < 3:
                            time.sleep(2.0 * (attempt + 1))
                            continue
                        self.send_response(resp.status)
                        self.send_header('Content-Type', resp.getheader('Content-Type', 'application/json'))
                        self.send_header('Content-Length', str(len(body)))
                        self.send_header('Connection', 'close')
                        self.end_headers()
                        self.wfile.write(body)
                        self.wfile.flush()
                        return
                    except Exception as e:
                        if attempt == 3:
                            b = json.dumps({'error': {'type': 'proxy_error', 'message': str(e)}}).encode()
                            self.send_response(502)
                            self.send_header('Content-Type', 'application/json')
                            self.send_header('Content-Length', str(len(b)))
                            self.send_header('Connection', 'close')
                            self.end_headers()
                            self.wfile.write(b)
                            return
                        time.sleep(2.0 * (attempt + 1))
                    finally:
                        if conn:
                            try: conn.close()
                            except Exception: pass
                return

            # Streaming SSE passthrough
            conn = None
            try:
                conn = self._connect()
                conn.request(method, req_path, body=raw, headers=hdrs)
                resp = conn.getresponse()
                if resp.status != 200:
                    body = resp.read()
                    self.send_response(resp.status)
                    self.send_header('Content-Type', resp.getheader('Content-Type', 'application/json'))
                    self.send_header('Content-Length', str(len(body)))
                    self.send_header('Connection', 'close')
                    self.end_headers()
                    self.wfile.write(body)
                    self.wfile.flush()
                    return
                self.send_response(200)
                self.send_header('Content-Type', resp.getheader('Content-Type', 'text/event-stream'))
                self.send_header('Cache-Control', 'no-cache')
                self.send_header('Connection', 'close')
                self.end_headers()
                while True:
                    chunk = resp.read(4096)
                    if not chunk:
                        break
                    self.wfile.write(chunk)
                    self.wfile.flush()
            except Exception:
                pass
            finally:
                if conn:
                    try: conn.close()
                    except Exception: pass

        def do_POST(self): self._fwd('POST')
        def do_GET(self): self._fwd('GET')
    return Proxy

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--listen', type=int, required=True)
    ap.add_argument('--bind', default='0.0.0.0')
    ap.add_argument('--upstream', required=True)
    ap.add_argument('--model', required=True)
    ap.add_argument('--key-env', required=True)
    ap.add_argument('--thinking-budget', type=int, default=16384)
    args = ap.parse_args()
    key = os.environ.get(args.key_env, '')
    assert key, f'Missing env {args.key_env}'
    srv = FastServer((args.bind, args.listen), make_handler(args.upstream, args.model, key, args.thinking_budget))
    srv.serve_forever()
