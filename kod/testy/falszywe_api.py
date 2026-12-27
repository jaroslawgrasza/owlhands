"""Udawane API Claude'a na 127.0.0.1. Pod nim idzie prawdziwy silnik Claude Code, więc sprawdza się prawdziwe zachowanie (piaskownica, praca w tle,
koniec tury), a modelu nie ma: odpowiedzi głównej rozmowy są spisane z góry. Zero kosztów, nic nie wychodzi do sieci.

Scenariusz: lista odpowiedzi głównej rozmowy. Odpowiedź to lista bloków ("tekst", str) albo ("narz", nazwa, dane), albo funkcja (zapytanie) -> bloki,
albo liczba: API odmawia i oddaje taki błąd HTTP."""
import http.server
import json
import os
import tempfile
import threading
import time


def zdarzenia(bloki, model):
    """Bloki jako strumień SSE takiej postaci, jaką oddaje API."""
    uid = f"msg_{time.time_ns()}"
    yield "message_start", {"type": "message_start", "message": {"id": uid, "type": "message", "role": "assistant", "model": model, "content": [],
          "stop_reason": None, "stop_sequence": None, "usage": {"input_tokens": 10, "output_tokens": 1, "cache_read_input_tokens": 0, "cache_creation_input_tokens": 0}}}
    narz = False
    for i, b in enumerate(bloki):
        if b[0] == "tekst":
            yield "content_block_start", {"type": "content_block_start", "index": i, "content_block": {"type": "text", "text": ""}}
            yield "content_block_delta", {"type": "content_block_delta", "index": i, "delta": {"type": "text_delta", "text": b[1]}}
        else:
            narz = True
            yield "content_block_start", {"type": "content_block_start", "index": i, "content_block": {"type": "tool_use", "id": f"toolu_{time.time_ns()}{i}", "name": b[1], "input": {}}}
            yield "content_block_delta", {"type": "content_block_delta", "index": i, "delta": {"type": "input_json_delta", "partial_json": json.dumps(b[2], ensure_ascii=False)}}
        yield "content_block_stop", {"type": "content_block_stop", "index": i}
    yield "message_delta", {"type": "message_delta", "delta": {"stop_reason": "tool_use" if narz else "end_turn", "stop_sequence": None}, "usage": {"output_tokens": 20}}
    yield "message_stop", {"type": "message_stop"}


class Api:
    def __init__(self, scenariusz, glowna=lambda z: any(n.get("name") == "Bash" for n in z.get("tools") or [])):
        self.scenariusz, self.glowna, self.zapytania, self.inne, self.zamek = list(scenariusz), glowna, [], [], threading.Lock()
        api = self

        class Obsluga(http.server.BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *a): pass

            def odpowiedz(self, kod, tresc, typ="application/json"):
                self.send_response(kod)
                self.send_header("content-type", typ)
                self.send_header("content-length", str(len(tresc)))
                self.end_headers()
                self.wfile.write(tresc)

            def do_GET(self): self.odpowiedz(404, b"{}")
            def do_HEAD(self): self.odpowiedz(200, b"")

            def do_POST(self):
                cialo = self.rfile.read(int(self.headers.get("content-length") or 0))
                if "/v1/messages" not in self.path or "count_tokens" in self.path:
                    return self.odpowiedz(200, b'{"input_tokens": 10}')
                z = json.loads(cialo)
                with api.zamek:
                    if api.glowna(z):
                        api.zapytania.append(z)
                        bloki = api.scenariusz.pop(0) if api.scenariusz else [("tekst", "Koniec scenariusza.")]
                    else:
                        api.inne.append(z)
                        bloki = [("tekst", "ok")]
                if callable(bloki):
                    bloki = bloki(z)
                if isinstance(bloki, int):   # błąd zamiast odpowiedzi
                    return self.odpowiedz(bloki, b'{"type": "error", "error": {"type": "api_error", "message": "Internal server error"}}')
                if z.get("stream"):
                    sse = "".join(f"event: {n}\ndata: {json.dumps(d, ensure_ascii=False)}\n\n" for n, d in zdarzenia(bloki, z.get("model", "x")))
                    return self.odpowiedz(200, sse.encode(), "text/event-stream")
                tresc = [{"type": "text", "text": b[1]} if b[0] == "tekst" else {"type": "tool_use", "id": f"toolu_{time.time_ns()}", "name": b[1], "input": b[2]} for b in bloki]
                self.odpowiedz(200, json.dumps({"id": "msg_x", "type": "message", "role": "assistant", "model": z.get("model"), "content": tresc,
                                                "stop_reason": "end_turn", "stop_sequence": None, "usage": {"input_tokens": 1, "output_tokens": 1}}).encode())

        self.serwer = http.server.ThreadingHTTPServer(("127.0.0.1", 0), Obsluga)
        threading.Thread(target=self.serwer.serve_forever, daemon=True).start()
        self.dom = tempfile.mkdtemp(prefix="sowa-falszywe-api-")   # ustawienia i historia silnika: osobno, nic nie trafia do ~/.claude

    def env(self):
        return {"ANTHROPIC_BASE_URL": f"http://127.0.0.1:{self.serwer.server_port}", "ANTHROPIC_API_KEY": "sk-ant-api03-falszywy", "ANTHROPIC_AUTH_TOKEN": "",
                "CLAUDE_CONFIG_DIR": self.dom, "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1", "DISABLE_TELEMETRY": "1", "DISABLE_ERROR_REPORTING": "1", "DISABLE_AUTOUPDATER": "1"}

    def wyniki_narzedzi(self):
        """Co model dostałby jako wyniki narzędzi: (czy błąd, treść), po kolei."""
        w = []
        for m in (self.zapytania[-1]["messages"] if self.zapytania else []):
            for b in m["content"] if isinstance(m["content"], list) else []:
                if b.get("type") == "tool_result":
                    t = b["content"] if isinstance(b.get("content"), str) else " ".join(x.get("text", "<" + x["type"] + ">") for x in b.get("content") or [])
                    w.append((bool(b.get("is_error")), t))
        return w
