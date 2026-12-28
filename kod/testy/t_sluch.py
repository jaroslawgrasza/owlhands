"""Słuchanie tego, co gra na Macu: Astra przez podstawiony app-server. Bez sieci, bez dźwięku i bez aplikacji ChatGPT."""
import sys
import tempfile
import threading
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))
import astra  # noqa: E402
import sluch  # noqa: E402
import udawana_astra  # noqa: E402

BLEDY = []


def sprawdz(jest, ma, opis):
    print(("PASS " if jest == ma else f"FAIL (jest {jest!r}, ma {ma!r}) ") + opis)
    if jest != ma:
        BLEDY.append(opis)


folder = Path(tempfile.mkdtemp())
serwer, przyszlo = udawana_astra.postaw()
astra.CODEX = [serwer]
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
watek = udawana_astra.przyszlo(przyszlo, "thread/start")[0]
sprawdz((watek.get("isolatedDynamicTools"), watek.get("environments"), watek.get("dynamicTools")), (True, [], []), "słuch pyta w odciętym wątku: bez plików, terminala i internetu")
s.zamknij()

print("\nBŁĘDY:", BLEDY or "brak")
raise SystemExit(bool(BLEDY))
