"""Słuchanie tego, co gra na Macu: Astra przez podstawiony app-server. Bez sieci, bez dźwięku i bez aplikacji ChatGPT."""
import stat
import sys
import tempfile
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import sluch  # noqa: E402

BLEDY = []


def sprawdz(jest, ma, opis):
    print(("PASS " if jest == ma else f"FAIL (jest {jest!r}, ma {ma!r}) ") + opis)
    if jest != ma:
        BLEDY.append(opis)


folder = Path(tempfile.mkdtemp())
serwer, program = folder / "codex", folder / "serwer.py"
serwer.write_text(f'#!/bin/sh\nexec "{sys.executable}" "{program}"\n')   # w ścieżce Pythona jest spacja, a „#!” jej nie przyjmuje
program.write_text("""import json, sys, time
n = 0
def pisz(m): print(json.dumps(m), flush=True)
for l in sys.stdin:
    m = json.loads(l)
    if m["method"] == "initialized": continue
    if m["method"] == "thread/start": n += 1
    pisz({"id": m["id"], "result": {"thread": {"id": f"w{n}"}}})
    if m["method"] == "turn/start":
        pytanie = m["params"]["input"][1]["text"]
        time.sleep(float(pytanie.split()[0]))
        pisz({"method": "item/completed", "params": {"item": {"type": "agentMessage", "text": f"odpowiedź na: {pytanie}"}}})
        pisz({"method": "turn/completed", "params": {"turn": {"status": "completed"}}})
""")
serwer.chmod(serwer.stat().st_mode | stat.S_IXUSR)
sluch.CODEX = [serwer]
nagranie = folder / "a.wav"
nagranie.write_bytes(b"")

s = sluch.Sluch()
sprawdz(s.posluchaj(str(nagranie), "0 co to za utwór"), "odpowiedź na: 0 co to za utwór", "pytanie i odpowiedź")


def przerwane(pytanie, po):
    dosc, t = threading.Event(), time.time()
    threading.Timer(po, dosc.set).start()
    try:
        return s.posluchaj(str(nagranie), pytanie, dosc=dosc.is_set), time.time() - t
    except sluch.BrakSluchu as b:
        return str(b), time.time() - t


# 23.12.2026: „to nie to” czekało 41 s, bo Sowa słuchała piosenki do końca
co, ile = przerwane("5 co to za utwór", .3)
sprawdz((co, ile < .8), ("Przestałam słuchać.", True), f"przerwane kończy się od razu ({ile:.2f} s)")
sprawdz(s.posluchaj(str(nagranie), "0.1 a to"), "odpowiedź na: 0.1 a to", "następne pytanie dostaje swoją odpowiedź, a nie spóźnioną z poprzedniego")
for i in range(5):
    przerwane("5 pierwsze", .05)
    sprawdz(s.posluchaj(str(nagranie), f"0 drugie {i}"), f"odpowiedź na: 0 drugie {i}", "zaraz po przerwaniu też")
try:
    s.posluchaj(str(nagranie), "3 długo", limit_s=.3)
    sprawdz(True, False, "limit czasu działa jak dotąd")
except sluch.BrakSluchu as b:
    sprawdz(str(b), "Nie doczekałam się odpowiedzi o dźwięku.", "limit czasu działa jak dotąd")
s.zamknij()

print("\nBŁĘDY:", BLEDY or "brak")
raise SystemExit(bool(BLEDY))
