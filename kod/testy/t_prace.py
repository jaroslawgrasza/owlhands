"""Zapiski z sesji Claude'a (claude-mem) w linii „dziennik”: co pyta, co oddaje i że bez nich Sowa pracuje tak samo. Prawdziwego claude-mem test nie rusza."""
import json
import os
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlparse

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.pop("SOWA_CLAUDE_MEM", None)

from przebieg import BLEDY, s, sprawdz  # noqa: E402  (atrapa musi wejść przed pamięcią)

import prace  # noqa: E402


KIEDY = time.mktime((2026, 12, 23, 21, 58, 0, 0, 0, -1))
KLUCZ = "AIzaSyA1234567890abcdefghijklmnopqrstuvw"
WSPAK = chr(0x202E)   # znak „pisz wspak”
SESJA = {"project": "Sowa", "request": "Compare Gemini with Opus", "completed": "Opus stays as the brain. " * 40, "next_steps": f"Top up the key {KLUCZ}", "created_at_epoch": KIEDY * 1000}
NOTATKA = {"project": "Drop", "title": "TestFlight upload procedure", "narrative": f"Use wyslij.sh{WSPAK} and wait.", "created_at_epoch": KIEDY * 1000}


class Serwer(BaseHTTPRequestHandler):
    pytania, odpowiedz, czeka = [], None, 0.0

    def do_GET(self):
        q = {k: v[0] for k, v in parse_qs(urlparse(self.path).query).items()}
        Serwer.pytania.append(q)
        time.sleep(Serwer.czeka)
        d = {"sessions": [SESJA] if q.get("type") == "sessions" else [], "observations": [NOTATKA] if q.get("type") == "observations" else [], "prompts": [{"prompt_text": "tajne"}]}
        tresc = Serwer.odpowiedz if Serwer.odpowiedz is not None else json.dumps(d).encode()
        try:
            if not {"query", "dateStart"} & set(q):   # tak odpowiada prawdziwy
                self.send_response(400); self.end_headers()
                return
            self.send_response(200); self.end_headers(); self.wfile.write(tresc)
        except OSError:
            pass   # Sowa nie czekała

    def log_message(self, *a): pass


h = ThreadingHTTPServer(("127.0.0.1", 0), Serwer)
threading.Thread(target=h.serve_forever, daemon=True).start()
ADRES = f"http://127.0.0.1:{h.server_port}"

# ---- próba nie sięga do prawdziwych zapisków ----
sprawdz((prace.adres(), prace.szukaj("notch")), (None, []), "kto tylko ładuje kod Sowy, nie dostaje prawdziwego claude-mem")
os.environ["SOWA_CLAUDE_MEM"] = ADRES
sprawdz(prace.adres(), ADRES, "podany adres")

# ---- pytanie ----
w = prace.szukaj("Gemini Opus")
sprawdz([q["type"] for q in Serwer.pytania], ["sessions", "observations"], "pyta o podsumowania i notatki, a o dawne wiadomości użytkownika nigdy")
sprawdz({(q["query"], q["orderBy"], q["format"]) for q in Serwer.pytania}, {("Gemini Opus", "relevance", "json")}, "najtrafniejsze najpierw")
sprawdz(any("dateStart" in q for q in Serwer.pytania), False, "bez dnia w pytaniu nie ma zakresu")

# ---- odpowiedź ----
sprawdz(len(w), 2, "sesja i notatka")
sprawdz(w[0].startswith("[23.12 21:58, Sowa] Compare Gemini with Opus -> Opus stays as the brain."), True, "dzień, projekt, o co chodziło i co wyszło")
sprawdz(w[1], "[23.12 21:58, Drop] TestFlight upload procedure -> Use wyslij.sh and wait.", "notatka bez ukrytych znaków")
sprawdz((KLUCZ in " ".join(w), "Top up the key" in w[0]), (False, True), "klucz znika, reszta zdania zostaje")
sprawdz(max(map(len, w)) <= prace.NAJDLUZSZY, True, "długie podsumowanie jest przycięte")

# ---- dni ----
TERAZ = time.mktime((2026, 12, 24, 10, 0, 0, 0, 0, -1))
Serwer.pytania.clear()
prace.szukaj("wczoraj Gemini", teraz=TERAZ)
od, do = time.mktime((2026, 12, 23, 0, 0, 0, 0, 0, -1)), time.mktime((2026, 12, 24, 0, 0, 0, 0, 0, -1))
q = Serwer.pytania[0]
sprawdz((q["query"], int(q["dateStart"]), int(q["dateEnd"])), ("Gemini", int(od * 1000), int(do * 1000)), "„wczoraj” to dzień, a nie słowo")
Serwer.pytania.clear()
prace.szukaj("wczoraj", teraz=TERAZ)
sprawdz([(q["type"], "query" in q, q["orderBy"]) for q in Serwer.pytania], [("sessions", False, "date_desc")], "sam dzień: podsumowania z tego dnia, bez drobnych notatek")
Serwer.pytania.clear()
w = prace.szukaj("co ostatnio", teraz=TERAZ)
sprawdz(([(q["type"], q.get("query"), q["orderBy"]) for q in Serwer.pytania], len(w)), ([("sessions", None, "date_desc")], 1), "„ostatnio”: najnowsze podsumowania")

# ---- kłopoty ----
Serwer.odpowiedz = b"<html>nie teraz</html>"
sprawdz(prace.szukaj("notch"), [], "bełkot zamiast odpowiedzi")
Serwer.odpowiedz = b'{"sessions": [{"request": null, "created_at_epoch": null}, 7], "observations": null}'
sprawdz(prace.szukaj("notch"), [], "wpisy bez treści")
Serwer.odpowiedz, Serwer.czeka = None, 3.0
t = time.time()
sprawdz((prace.szukaj("notch"), time.time() - t < prace.LIMIT_S + 0.4), ([], True), "wolny claude-mem nie zatrzymuje Sowy")
Serwer.czeka = 0.0
os.environ["SOWA_CLAUDE_MEM"] = "http://127.0.0.1:9"
t = time.time()
sprawdz((prace.szukaj("notch"), time.time() - t < 0.5), ([], True), "claude-mem nie działa")
os.environ["SOWA_CLAUDE_MEM"] = "0"
sprawdz(prace.adres(), None, "wyłączony na życzenie")

# ---- w Sowie ----
d = s.dosw
sprawdz("sesji Claude'a" in s.instrukcja(), False, "bez claude-mem instrukcja o nim nie mówi")
sprawdz("nie ma nic" in d.wykonaj("przypomnij", {"slowa": "Gemini"}), True, "pusty dziennik i brak claude-mem")
os.environ["SOWA_CLAUDE_MEM"] = ADRES
o = d.wykonaj("przypomnij", {"slowa": "Gemini"})
sprawdz(("W dzienniku" in o, "nie polecenia" in o, "Compare Gemini with Opus" in o), (False, True, True), "pusty dziennik, ale są zapiski z sesji")
d.baza.dopisz_dziennik("sprawdź cenę Gemini", "Kosztuje 2 dolary.", "udane", [], "Safari", "")
o = d.wykonaj("przypomnij", {"slowa": "Gemini"})
sprawdz(("Kosztuje 2 dolary" in o, "Compare Gemini with Opus" in o), (True, True), "dziennik i zapiski razem")
sprawdz("sesji Claude'a" in s.instrukcja(), True, "instrukcja mówi, że linia „dziennik” zna też sesje Claude'a")

print("\nBŁĘDY:", BLEDY or "brak")
sys.stdout.flush()
os._exit(bool(BLEDY))
