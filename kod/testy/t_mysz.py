"""Ruch myszą niczego nie przerywa, a Sowa nie wyrywa użytkownikowi kursora. Cała Sowa z atrapą modelu i rąk, nic nie dotyka Maca.

2026-12-23: przesunięcie myszy kończyło zadanie, więc nie dało się dojechać do przycisku w notchu, żeby Sowę wyciszyć.
"""
import sys
import threading
import time
from types import SimpleNamespace

from atrapa import czekaj, rece, sowa2, zbuduj

BLEDY = []
s = zbuduj()
s.arg.na_sucho = False
m = s.mozg
sowa2.Pulpit.uspokoj = lambda self, *a, **k: True   # ekran atrapy stoi: nie ma na co czekać
SKALA = 1728 / 1463
kursor, kliki = [(0, 0)], []
rece.pozycja_myszy = lambda: kursor[0]


def sprawdz(warunek, opis, info=""):
    print(("PASS " if warunek else "FAIL ") + opis + ("" if warunek else f"   {str(info)[:600]}"))
    if not warunek:
        BLEDY.append(opis)


def klik(x, y, **k):
    kursor[0] = (x, y)
    kliki.append((time.time(), round(x / SKALA), round(y / SKALA)))


rece.klik = klik
rece.przesun = lambda x, y: kursor.__setitem__(0, (x, y))


def pokazane(t): return [d for n, d in s.ekran if n == t]
def odpowiedzi(): return [d["tekst"].replace("\xa0", " ") for d in pokazane("odpowiedz")]


def zacznij(*tury, tekst="Kliknij to pierwsze."):
    czekaj(lambda: s.zadanie is None and not m.zamek.locked())
    m.scenariusz[:] = list(tury)
    s.ekran.clear(), kliki.clear()
    kursor[0] = (0, 0)
    s.ucho.put(("tekst", tekst, time.time(), 0.3, 1.0))
    czekaj(lambda: s.zadanie is not None)
    return s.zadanie


def prowadz(sekundy, dokad=(860, 5)):
    """Użytkownik prowadzi mysz przez tyle sekund. Zwraca chwilę ostatniego ruchu."""
    x, y = kursor[0]
    n = max(1, round(sekundy / 0.02))
    for i in range(1, n + 1):
        kursor[0] = (x + (dokad[0] - x) * i / n, y + (dokad[1] - y) * i / n)
        ostatni = time.time()
        time.sleep(0.02)
    return ostatni


def narz(x, y): return ("narz", "left_click", {"x": x, "y": y})


# ---- ruch myszą w trakcie pracy ----
z = zacznij([[narz(100, 100)], [("pauza", 0.8), ("tekst", "Kliknęłam.")]])
czekaj(lambda: kliki)
time.sleep(0.1)
prowadz(0.3)
czekaj(lambda: s.zadanie is None)
sprawdz(odpowiedzi() == ["Kliknęłam."] and not pokazane("przerwane") and not z.stop.is_set(), "ruch myszą niczego nie przerywa", (z.powod, s.ekran))

# ---- wyciszenie w trakcie pracy ----
z = zacznij([[narz(100, 100)], [("pauza", 0.8), narz(200, 200)], [("tekst", "Zrobione oba.")]])
czekaj(lambda: kliki)
time.sleep(0.1)
prowadz(0.2)
s.od_wyspy({"t": "mikrofon", "wyciszony": True, "nr": 1})
sprawdz(s.wyciszona.value and s.zadanie is z, "w trakcie pracy da się dojechać do notcha i wyciszyć Sowę", (z.powod, s.ekran))
czekaj(lambda: s.zadanie is None, 6)
sprawdz(odpowiedzi() == ["Zrobione oba."] and [k[1:] for k in kliki] == [(100, 100), (200, 200)], "wyciszona kończy to, co robiła", (z.powod, kliki, s.ekran))
s.od_wyspy({"t": "mikrofon", "wyciszony": False, "nr": 2})

# ---- Sowa nie wyrywa kursora ----
z = zacznij([[narz(100, 100)], [("pauza", 0.3), narz(200, 200)], [("tekst", "Zrobione oba.")]])
czekaj(lambda: kliki)
time.sleep(0.1)
koniec_ruchu = prowadz(0.7)
sprawdz(len(kliki) == 1, "dopóki użytkownik prowadzi mysz, Sowa z klikiem czeka", kliki)
czekaj(lambda: s.zadanie is None, 6)
sprawdz(len(kliki) == 2 and kliki[1][0] - koniec_ruchu >= 0.4, "po zatrzymaniu zostaje chwila na własny klik użytkownika", (koniec_ruchu, kliki))

z = zacznij([[narz(100, 100)], [("pauza", 0.3), narz(200, 200)], [("tekst", "Zrobione oba.")]])
czekaj(lambda: kliki)
time.sleep(0.1)
stop = threading.Event()
threading.Thread(target=lambda: [prowadz(0.1, (300 + 100 * (i % 2), 300)) for i in range(80) if not stop.is_set()], daemon=True).start()
sprawdz(czekaj(lambda: len(kliki) == 2, 6) and 2.5 < kliki[1][0] - kliki[0][0] < 5, "mysz w ciągłym ruchu wstrzymuje klik najwyżej na 3 s", kliki)
stop.set()
czekaj(lambda: s.zadanie is None)

z = zacznij([[narz(100, 100), narz(900, 700), narz(100, 700), narz(900, 100)], [("tekst", "Zrobione.")]])
czekaj(lambda: s.zadanie is None)
sprawdz(len(kliki) == 4 and kliki[-1][0] - kliki[0][0] < 0.5, "własnych ruchów Sowa nie bierze za rękę użytkownika", kliki)

# ---- „stop” ----
z = zacznij([[narz(100, 100)], [("pauza", 3), ("tekst", "Kliknęłam.")]])
czekaj(lambda: kliki)
s.ucho.put(("tekst", "Stop.", time.time(), 0.3, 1.0))
sprawdz(czekaj(lambda: z.stop.is_set()) and bool(pokazane("przerwane")), "„stop” dalej przerywa od razu", s.ekran)
z = zacznij([[narz(100, 100)], [("pauza", 0.2), narz(200, 200)], [("tekst", "Zrobione oba.")]])
czekaj(lambda: kliki)
time.sleep(0.1)
prowadz(0.2)
s.ucho.put(("tekst", "Stop.", time.time(), 0.3, 1.0))
czekaj(lambda: s.zadanie is None)
time.sleep(0.8)
sprawdz(len(kliki) == 1, "„stop” działa też, gdy Sowa czeka na odłożenie myszy", kliki)

# ---- akcje w miejscu kursora (tylko --mozg api) ----
wcisniete = []
rece.wcisnij_lewy = lambda x, y, puszczony=False: wcisniete.append((x, y))
pulpit = sowa2.Pulpit(s, sowa2.Zadanie("przeciągnij to", time.time()), confirm=lambda kontekst: True)
kursor[0] = (640, 480)
sprawdz(pulpit._pt(None) == (640, 480), "zanim Sowa ruszy myszą, kursor pokazuje to, na co wskazuje użytkownik", pulpit._pt(None))
pulpit.mouse_move(None, SimpleNamespace(coordinate=[100, 100]))
pulpit.left_mouse_down(None, None)
kursor[0] = (640, 480)
pulpit.left_mouse_up(None, None)
sprawdz([(round(x), round(y)) for x, y in [*wcisniete, pulpit._pt(None)]] == [(118, 118)] * 3, "potem Sowa działa tam, gdzie sama zostawiła kursor", (wcisniete, pulpit._pt(None)))

print("\nBŁĘDY:", BLEDY or "brak")
sys.stdout.flush()
import os  # noqa: E402
os._exit(bool(BLEDY))
