"""Ikona na pasku menu razem z Sową: kliknięte w menu robi to samo co przycisk w notchu, a stan mikrofonu od razu wraca do ikony. Bez ekranu i bez dźwięku."""
import json
import os
import signal
import socket
import tempfile
from pathlib import Path

from atrapa import czekaj, sowa2, zbuduj
import pasek

BLEDY = []


def sprawdz(warunek, opis, info=""):
    print(("PASS " if warunek else "FAIL ") + opis + ("" if warunek else f"   {str(info)[:500]}"))
    if not warunek:
        BLEDY.append(opis)


s = zbuduj()
w_notchu = []
s.wyspa = lambda t, **dane: w_notchu.append((t, dane))
s.pokaz = lambda t, **dane: sowa2.Sowa2.pokaz(s, t, **dane)   # prawdziwe: to ono mówi ikonie o mikrofonie
pasek.z_ikony = lambda polaczenie: True
gniazdo = Path(tempfile.mkdtemp(prefix="pasek-", dir="/tmp")) / "pasek.sock"
s.pasek = pasek.Pasek(lambda: {"mikrofon": s.czuwa}, s.od_paska, gniazdo).start()
czekaj(gniazdo.exists)
ikona = socket.socket(socket.AF_UNIX)
ikona.connect(str(gniazdo))
ikona.settimeout(3)
czyta = ikona.makefile("r", encoding="utf-8")


def stan(): return json.loads(czyta.readline())["mikrofon"]
def klik(**zd): ikona.sendall(json.dumps(zd).encode() + b"\n")


sprawdz(stan() is True, "ikona od razu wie, że Sowa słucha")
klik(t="mikrofon", wlacz=False)
sprawdz(stan() is False and s.wyciszona.value and sowa2.czy_wyciszony(), "„Wycisz mikrofon” wycisza naprawdę i ikona przymyka oczy")
sprawdz(("mikrofon", {"wyciszony": True}) in w_notchu, "notch zasypia razem z nią", w_notchu)
klik(t="mikrofon", wlacz=True)
sprawdz(stan() is True and not s.wyciszona.value and not sowa2.czy_wyciszony(), "„Włącz mikrofon” budzi z powrotem")
s.od_wyspy({"t": "mikrofon", "wyciszony": True, "nr": 4})
sprawdz(stan() is False, "kliknięcie w notchu też widać na pasku")
klik(t="ustawienia")
sprawdz(czekaj(lambda: ("panel", {}) in w_notchu), "„Ustawienia…” otwierają panel w notchu", w_notchu)
zabite, prawdziwe = [], os.kill
os.kill = lambda pid, sygnal: zabite.append((pid, sygnal))
klik(t="wylacz")
sprawdz(czekaj(lambda: zabite) and zabite == [(os.getpid(), signal.SIGTERM)], "„Wyłącz Sowę” kończy ją tak samo jak Sowa.app", zabite)
os.kill = prawdziwe
s.pasek.zamknij()
sprawdz(czyta.readline() == "" and not gniazdo.exists(), "po wyłączeniu ikona wie, że Sowy nie ma, a gniazdo nie zostaje")

print("\nBŁĘDY:" if BLEDY else "\nWszystko przeszło.", *BLEDY, flush=True)
os._exit(bool(BLEDY))
